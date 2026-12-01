from enum import Enum
from typing import Any, Dict, List, Optional

from loguru import logger
from sqlalchemy.orm import Session

from src.services.cancel_emx_service import CancelEMXService
from src.services.email_service import EmailService
from src.services.host_service import HostService
from src.services.megabiz_service import MegabizService
from src.services.msmile_service import MsmileService
from src.services.host_service import HostService
from src.utils.config_loader import config


class ReconciliationStatus(str, Enum):
    """Status hasil reconciliation per transaksi."""
    MATCH = "MATCH"
    MISSING_IN_HOST = "MISSING_IN_HOST"
    FAILED_BOTH = "FAILED_BOTH"
    FAILED_CHANNEL_ONLY = "FAILED_CHANNEL_ONLY"


class ReconciliationService:
    """
    Service utama DWH untuk reconciliation transaksi valas.

    Flow (sesuai architecture diagram):
        1. Ambil data failed trx dari Megabiz & M-Smile (Reff No, Ticket EMX, Data Trx)
        2. Validasi no_reff terhadap tabel Host menggunakan deal_entry
        3. Jika tidak ditemukan di Host (MISSING_IN_HOST):
           - Kirim email notifikasi ke User TIBS + IT Recovery
           - Hit API EMX untuk cancel ticket (ticket_emx = fid)
    """

    def __init__(self, db: Session):
        self.db = db
        self.host_service = HostService()
        self.cancel_emx_service = CancelEMXService()

        email_cfg = config.email
        self.email_service = EmailService(
            smtp_host=email_cfg.smtp_host,
            smtp_port=email_cfg.smtp_port,
            smtp_user=email_cfg.username,
            smtp_password=email_cfg.password,
            from_email=email_cfg.sender_email,
        )
        self.to_emails = email_cfg.receiver_email
        self.cc_emails = email_cfg.cc_email

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        Jalankan seluruh proses reconciliation untuk Megabiz dan M-Smile.

        Args:
            start_date: ISO 8601 datetime string (e.g. '2024-12-01T00:00:00')
            end_date:   ISO 8601 datetime string (e.g. '2024-12-01T23:59:59')

        Returns:
            Gabungan hasil reconciliation kedua channel.
        """
        logger.info(f"=== Starting Reconciliation: {start_date} to {end_date} ===")

        megabiz_result = self.reconcile_channel(
            channel_name="MegaBiz",
            fetch_fn=lambda: MegabizService.get_failed_trx_megabiz(
                db=self.db, start_date=start_date, end_date=end_date
            ),
            start_date=start_date,
            end_date=end_date,
        )

        msmile_result = self.reconcile_channel(
            channel_name="M-Smile",
            fetch_fn=lambda: MsmileService.get_failed_trx_msmile(
                db=self.db, start_date=start_date, end_date=end_date
            ),
            start_date=start_date,
            end_date=end_date,
        )

        host_result = self.reconcile_channel(
            channel_name="Host",
            fetch_fn=lambda: HostService.get_trx_host_by_deal_entry(
                db=self.db, start_date=start_date, end_date=end_date
            ),
            start_date=start_date,
            end_date=end_date,
        )

        combined = {
            "period": {"start_date": start_date, "end_date": end_date},
            "megabiz": megabiz_result,
            "msmile": msmile_result,
            "host": host_result,
        
        }

        logger.info("=== Reconciliation Finished ===")
        logger.info(f"MegaBiz summary : {megabiz_result['summary']}")
        logger.info(f"M-Smile summary : {msmile_result['summary']}")
        logger.info(f"Host summary : {host_result['summary']}")


        return combined

    # ------------------------------------------------------------------
    # Core reconciliation per channel
    # ------------------------------------------------------------------

    def reconcile_channel(
        self,
        channel_name: str,
        fetch_fn,
        start_date: str,
        end_date: str,
    ) -> Dict[str, Any]:
        """
        Reconcile satu channel (Megabiz atau M-Smile) terhadap Host.

        Steps:
            1. Fetch failed transactions dari channel
            2. Untuk setiap trx, ambil no_reff lalu cek ke Host via deal_entry
            3. Jika MISSING_IN_HOST → kirim email + cancel EMX
        """
        logger.info(f"[{channel_name}] Fetching failed transactions ...")

        try:
            failed_trx_list: List[Dict[str, Any]] = fetch_fn()
        except Exception as e:
            logger.error(f"[{channel_name}] Failed to fetch transactions: {e}")
            raise

        logger.info(f"[{channel_name}] Found {len(failed_trx_list)} failed transactions")

        summary = {
            "total_failed": len(failed_trx_list),
            "missing_in_host": 0,
            "failed_both": 0,
            "failed_channel_only": 0,
            "email_sent": 0,
            "emx_cancelled": 0,
            "emx_cancel_failed": 0,
        }
        results: List[Dict[str, Any]] = []

        for trx in failed_trx_list:
            ticket_emx = trx.get("ticket_emx")
            no_reff = trx.get("no_reff")

            if not ticket_emx:
                logger.warning(f"[{channel_name}] Transaction missing ticket_emx, skipping: {trx}")
                continue

            # --- Step 2: Validasi ticket_emx ke Host (deal_entry) ---
            host_data = HostService.get_trx_host_by_deal_entry(
                db=self.db, deal_entry=ticket_emx
            )

            status = self._determine_status(trx, host_data)

            result_entry = {
                "ticket_emx": ticket_emx,
                "no_reff": no_reff,
                "channel": channel_name,
                "status": status.value,
                "channel_data": trx,
                "host_data": host_data,
            }

            # --- Step 3: Jika error → email + cancel EMX ---
            if status == ReconciliationStatus.MISSING_IN_HOST:
                summary["missing_in_host"] += 1

                # 3a. Kirim email notifikasi
                email_ok = self._send_notification_email(
                    channel_name=channel_name,
                    trx=trx,
                    status=status,
                )
                if email_ok:
                    summary["email_sent"] += 1

                # 3b. Cancel ticket EMX (ticket_emx = fid)
                cancel_ok = self._cancel_emx_ticket(ticket_emx)
                if cancel_ok:
                    summary["emx_cancelled"] += 1
                else:
                    summary["emx_cancel_failed"] += 1

                result_entry["email_sent"] = email_ok
                result_entry["emx_cancelled"] = cancel_ok

            elif status == ReconciliationStatus.FAILED_BOTH:
                summary["failed_both"] += 1

                # Gagal di kedua sisi → kirim email + cancel EMX juga
                email_ok = self._send_notification_email(
                    channel_name=channel_name,
                    trx=trx,
                    status=status,
                )
                if email_ok:
                    summary["email_sent"] += 1

                cancel_ok = self._cancel_emx_ticket(ticket_emx)
                if cancel_ok:
                    summary["emx_cancelled"] += 1
                else:
                    summary["emx_cancel_failed"] += 1

                result_entry["email_sent"] = email_ok
                result_entry["emx_cancelled"] = cancel_ok

            elif status == ReconciliationStatus.FAILED_CHANNEL_ONLY:
                summary["failed_channel_only"] += 1

            results.append(result_entry)

        logger.info(f"[{channel_name}] Reconciliation done: {summary}")

        return {
            "summary": summary,
            "results": results,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _determine_status(
        trx: Dict[str, Any],
        host_data: Optional[Dict[str, Any]],
    ) -> ReconciliationStatus:
        """
        Tentukan status reconciliation berdasarkan data channel vs host.

        - MISSING_IN_HOST  : no_reff tidak ditemukan di tabel Host
        - FAILED_BOTH      : Gagal di channel DAN error di Host
        - FAILED_CHANNEL_ONLY : Gagal di channel tapi sukses di Host
        """
        if host_data is None:
            return ReconciliationStatus.MISSING_IN_HOST

        host_error = host_data.get("error_code", "")
        if host_error and host_error != "00":
            return ReconciliationStatus.FAILED_BOTH

        return ReconciliationStatus.FAILED_CHANNEL_ONLY

    def _send_notification_email(
        self,
        channel_name: str,
        trx: Dict[str, Any],
        status: ReconciliationStatus,
    ) -> bool:
        """Kirim email notifikasi transaksi gagal ke User TIBS + IT Recovery."""
        try:
            nama_key = "nama_perusahaan" if trx.get("nama_perusahaan") else "nama_nasabah"

            # Format data sesuai template requirement (Bahasa Indonesia)
            trx_data = {
                "Tanggal/Jam": str(trx.get("tanggal_trx", "-")),
                "Nama Nasabah" if nama_key == "nama_nasabah" else "Nama Perusahaan": trx.get(nama_key, "-"),
                "ID Transaksi": trx.get("id_transaksi", "-"),
                "No Dokumen": trx.get("no_dokumen", "-"),
                "Tiket No. EMX": trx.get("ticket_emx", "-"),
                "Tipe Transaksi": trx.get("tipe_transaksi", "-"),
                "Dari Rekening": f"{trx.get('debit_account_no', '-')} - {trx.get('debit_account_curr', '-')} - {trx.get('debit_account_name', '-')}",
                "Ke Rekening": f"{trx.get('credit_account_no', '-')} - {trx.get('credit_account_curr', '-')} - {trx.get('credit_account_name', '-')}",
                "Nama Bank Tujuan": trx.get("nama_bank_tujuan", "-"),
                "Jumlah": f"{trx.get('amount_curr', '-')} {trx.get('amount_trx', '-')}",
                "Biaya": f"{trx.get('fee_curr', '-')} {trx.get('fee_trx', '-')}",
                "Total Debit": f"{trx.get('total_debit_curr', '-')} {trx.get('total_debit', '-')}",
                "No Referensi": trx.get("no_reff", "-"),
                "Berita": trx.get("berita", "-"),
                "Mode Instruksi": trx.get("mode_instruksi", "-"),
                "Tanggal Instruksi": trx.get("tanggal_instruksi", "-"),
                "Berita Tambahan": trx.get("berita_tambahan", "-"),
            }

            trx_type = trx.get("tipe_transaksi", "Valas")

            success = self.email_service.send_failed_transaction_alert(
                channel=channel_name,
                trx_type=trx_type,
                transaction_data=trx_data,
                to_emails=self.to_emails,
                cc_emails=self.cc_emails,
            )

            if success:
                logger.info(
                    f"Email sent for ticket_emx={trx.get('ticket_emx')}"
                )
            else:
                logger.warning(
                    f"Email failed for ticket_emx={trx.get('ticket_emx')}"
                )

            return success

        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False

    def _cancel_emx_ticket(self, ticket_emx: str) -> bool:
        """
        Cancel ticket EMX via API.
        ticket_emx pada tabel Megabiz/M-Smile = fid pada API EMX.
        flag '1' = cancel.
        """
        try:
            logger.info(f"Cancelling EMX ticket: fid={ticket_emx}")

            result = self.cancel_emx_service.update_emx_flag(
                fid=ticket_emx,
                flag="1",
            )

            logger.info(f"EMX cancel success for fid={ticket_emx}: {result}")
            return True

        except Exception as e:
            logger.error(f"EMX cancel failed for fid={ticket_emx}: {e}")
            return False
