"""
Seed sample data untuk testing reconciliation.

Skenario yang di-seed:
    1. Megabiz - MISSING_IN_HOST  : ticket_emx ada, no_reff TIDAK ada di Host
    2. Megabiz - FAILED_BOTH      : ticket_emx ada, no_reff ada di Host tapi error
    3. Megabiz - FAILED_CHANNEL_ONLY : ticket_emx ada, no_reff ada di Host dan sukses
    4. Megabiz - FAILED_CHANNEL_ONLY (tambahan) : ticket_emx ada, no_reff ada di Host dan sukses
    5. M-Smile - MISSING_IN_HOST  : ticket_emx ada, no_reff TIDAK ada di Host
    6. M-Smile - FAILED_BOTH      : ticket_emx ada, no_reff ada di Host tapi error
    7. M-Smile - FAILED_CHANNEL_ONLY : ticket_emx ada, no_reff ada di Host dan sukses
    8. M-Smile - FAILED_CHANNEL_ONLY (tambahan) : ticket_emx ada, no_reff ada di Host dan sukses

Usage:
    uv run scripts/seed_sample_data.py
    uv run scripts/seed_sample_data.py --clear   # hapus data seed dulu sebelum insert
"""

import argparse
import sys
from datetime import datetime

from loguru import logger
from sqlalchemy.orm import Session

sys.path.insert(0, ".")

from src.db import SessionLocal
from src.models.host_model import Host
from src.models.megabiz_model import Megabiz
from src.models.msmile_model import Msmile


# ------------------------------------------------------------------
# Sample data definitions
# ------------------------------------------------------------------

TODAY = datetime.now().strftime("%Y-%m-%d")
NOW = datetime.now()
VDATE6 = datetime.now().strftime("%y%m%d")       # YYMMDD = 6 chars
VDATE7 = datetime.now().strftime("%Y%m%d")[:7]   # 7 chars

# Host records - dipakai sebagai referensi validasi (deal_entry = ticket_emx dari channel)
HOST_SAMPLES = [
    # deal_entry=EMX-MB-002 → error di host (FAILED_BOTH untuk Megabiz)
    # ticket_emx dari Megabiz dipakai sebagai deal_entry di Host
    Host(
        deal_entry="EMXMB002",
        buy_or_sell="B",
        valas_type="SP",
        account_number="0101234567890",
        currency="USD",
        amount="5000000",
        branch="001",
        io_rate="15500.00",
        branch_rate="15500.00",
        customer_rate="15600.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="ERR",
        error_desc="Host processing failed - timeout",
    ),
    # deal_entry=EMX-MB-003 → sukses di host (FAILED_CHANNEL_ONLY untuk Megabiz)
    Host(
        deal_entry="EMXMB003",
        buy_or_sell="S",
        valas_type="SP",
        account_number="0101234567891",
        currency="USD",
        amount="3000000",
        branch="001",
        io_rate="15500.00",
        branch_rate="15500.00",
        customer_rate="15600.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="00",
        error_desc="Success",
    ),
    # deal_entry=EMX-MS-002 → error di host (FAILED_BOTH untuk M-Smile)
    Host(
        deal_entry="EMXMS002",
        buy_or_sell="B",
        valas_type="SP",
        account_number="0109876543210",
        currency="SGD",
        amount="2000000",
        branch="002",
        io_rate="11500.00",
        branch_rate="11500.00",
        customer_rate="11600.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="ERR",
        error_desc="Core system rejected - invalid acct",
    ),
    # deal_entry=EMX-MS-003 → sukses di host (FAILED_CHANNEL_ONLY untuk M-Smile)
    Host(
        deal_entry="EMXMS003",
        buy_or_sell="S",
        valas_type="SP",
        account_number="0109876543211",
        currency="SGD",
        amount="1500000",
        branch="002",
        io_rate="11500.00",
        branch_rate="11500.00",
        customer_rate="11600.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="00",
        error_desc="Success",
    ),
    # deal_entry=EMX-MB-004 → sukses di host (FAILED_CHANNEL_ONLY tambahan untuk Megabiz)
    Host(
        deal_entry="EMXMB004",
        buy_or_sell="B",
        valas_type="SP",
        account_number="0101234567892",
        currency="EUR",
        amount="2500000",
        branch="003",
        io_rate="16500.00",
        branch_rate="16500.00",
        customer_rate="16600.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="00",
        error_desc="Success",
    ),
    # deal_entry=EMX-MS-004 → sukses di host (FAILED_CHANNEL_ONLY tambahan untuk M-Smile)
    Host(
        deal_entry="EMXMS004",
        buy_or_sell="B",
        valas_type="SP",
        account_number="0109876543212",
        currency="JPY",
        amount="5000000",
        branch="004",
        io_rate="105.50",
        branch_rate="105.50",
        customer_rate="106.00",
        value_date6=VDATE6,
        value_date7=VDATE7,
        error_code="00",
        error_desc="Success",
    ),
]

# Megabiz failed transactions (error_code != '00')
MEGABIZ_SAMPLES = [
    # Skenario 1: MISSING_IN_HOST - no_reff tidak ada di Host
    Megabiz(
        tanggal_trx=NOW,
        nama_perusahaan="PT. MEGA CORPORA",
        id_transaksi="MB-TRX-001",
        no_dokumen="DOC-MB-001",
        ticket_emx="EMXMB001",
        tipe_transaksi="International",
        debit_account_no="0101111111111",
        debit_account_name="PT. MEGA CORPORA",
        debit_account_curr="IDR",
        credit_account_no="0101111111112",
        credit_account_name="PT. MEGA CORPORA",
        credit_account_curr="USD",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="USD",
        amount_trx="10000000",
        fee_curr="IDR",
        fee_trx="50000",
        total_debit="10050000",
        total_debit_curr="IDR",
        no_reff="RMB001NE",
        berita="Pembelian USD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E01",
        error_desc="Transaction failed - reff not in host",
    ),
    # Skenario 2: FAILED_BOTH - no_reff ada di Host tapi host juga error
    Megabiz(
        tanggal_trx=NOW,
        nama_perusahaan="PT. MEGA CORPORA",
        id_transaksi="MB-TRX-002",
        no_dokumen="DOC-MB-002",
        ticket_emx="EMXMB002",
        tipe_transaksi="Valas Overbooking",
        debit_account_no="0101234567890",
        debit_account_name="PT. MEGA CORPORA",
        debit_account_curr="IDR",
        credit_account_no="0101234567891",
        credit_account_name="PT. MEGA CORPORA",
        credit_account_curr="USD",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="USD",
        amount_trx="5000000",
        fee_curr="IDR",
        fee_trx="25000",
        total_debit="5025000",
        total_debit_curr="IDR",
        no_reff="RMB002",
        berita="Pembelian USD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E02",
        error_desc="Transaction failed - host timeout",
    ),
    # Skenario 3: FAILED_CHANNEL_ONLY - no_reff ada di Host dan host sukses
    Megabiz(
        tanggal_trx=NOW,
        nama_perusahaan="PT. MEGA CORPORA",
        id_transaksi="MB-TRX-003",
        no_dokumen="DOC-MB-003",
        ticket_emx="EMXMB003",
        tipe_transaksi="Valas Overbooking",
        debit_account_no="0101234567891",
        debit_account_name="PT. MEGA CORPORA",
        debit_account_curr="USD",
        credit_account_no="0101234567890",
        credit_account_name="PT. MEGA CORPORA",
        credit_account_curr="IDR",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="USD",
        amount_trx="3000000",
        fee_curr="IDR",
        fee_trx="15000",
        total_debit="3015000",
        total_debit_curr="IDR",
        no_reff="RMB003",
        berita="Penjualan USD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E03",
        error_desc="Channel error - retry exceeded",
    ),
    # Skenario 7: FAILED_CHANNEL_ONLY tambahan - no_reff ada di Host dan host sukses
    Megabiz(
        tanggal_trx=NOW,
        nama_perusahaan="PT. MEGA INDO",
        id_transaksi="MB-TRX-004",
        no_dokumen="DOC-MB-004",
        ticket_emx="EMXMB004",
        tipe_transaksi="International",
        debit_account_no="0101234567892",
        debit_account_name="PT. MEGA INDO",
        debit_account_curr="IDR",
        credit_account_no="0101234567893",
        credit_account_name="PT. MEGA INDO",
        credit_account_curr="EUR",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="EUR",
        amount_trx="2500000",
        fee_curr="IDR",
        fee_trx="12500",
        total_debit="2512500",
        total_debit_curr="IDR",
        no_reff="RMB004",
        berita="Pembelian EUR",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E04",
        error_desc="Channel processing failed - validation error",
    ),
]

# M-Smile failed transactions (error_code != '00')
MSMILE_SAMPLES = [
    # Skenario 4: MISSING_IN_HOST - no_reff tidak ada di Host
    Msmile(
        tanggal_trx=NOW,
        nama_nasabah="PT. ASURANSI JIWA MEGA INDONESIA",
        id_transaksi="MS-TRX-001",
        no_dokumen="DOC-MS-001",
        ticket_emx="EMXMS001",
        tipe_transaksi="Valas Overbooking",
        debit_account_no="0109999999991",
        debit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        debit_account_curr="IDR",
        credit_account_no="0109999999992",
        credit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        credit_account_curr="SGD",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="SGD",
        amount_trx="8000000",
        fee_curr="IDR",
        fee_trx="40000",
        total_debit="8040000",
        total_debit_curr="IDR",
        no_reff="RMS001NE",
        berita="Pembelian SGD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E01",
        error_desc="Transaction failed - connection refused",
    ),
    # Skenario 5: FAILED_BOTH - no_reff ada di Host tapi host juga error
    Msmile(
        tanggal_trx=NOW,
        nama_nasabah="PT. ASURANSI JIWA MEGA INDONESIA",
        id_transaksi="MS-TRX-002",
        no_dokumen="DOC-MS-002",
        ticket_emx="EMXMS002",
        tipe_transaksi="International",
        debit_account_no="0109876543210",
        debit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        debit_account_curr="IDR",
        credit_account_no="0109876543211",
        credit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        credit_account_curr="SGD",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="SGD",
        amount_trx="2000000",
        fee_curr="IDR",
        fee_trx="10000",
        total_debit="2010000",
        total_debit_curr="IDR",
        no_reff="RMS002",
        berita="Pembelian SGD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E02",
        error_desc="Transaction failed - invalid account",
    ),
    # Skenario 6: FAILED_CHANNEL_ONLY - no_reff ada di Host dan host sukses
    Msmile(
        tanggal_trx=NOW,
        nama_nasabah="PT. ASURANSI JIWA MEGA INDONESIA",
        id_transaksi="MS-TRX-003",
        no_dokumen="DOC-MS-003",
        ticket_emx="EMXMS003",
        tipe_transaksi="Valas Overbooking",
        debit_account_no="0109876543211",
        debit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        debit_account_curr="SGD",
        credit_account_no="0109876543210",
        credit_account_name="PT. ASURANSI JIWA MEGA INDONESIA",
        credit_account_curr="IDR",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="SGD",
        amount_trx="1500000",
        fee_curr="IDR",
        fee_trx="7500",
        total_debit="1507500",
        total_debit_curr="IDR",
        no_reff="RMS003",
        berita="Penjualan SGD",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E03",
        error_desc="Channel timeout - partial processed",
    ),
    # Skenario 8: FAILED_CHANNEL_ONLY tambahan - no_reff ada di Host dan host sukses
    Msmile(
        tanggal_trx=NOW,
        nama_nasabah="PT. MEGA FINANCE",
        id_transaksi="MS-TRX-004",
        no_dokumen="DOC-MS-004",
        ticket_emx="EMXMS004",
        tipe_transaksi="International",
        debit_account_no="0109876543212",
        debit_account_name="PT. MEGA FINANCE",
        debit_account_curr="IDR",
        credit_account_no="0109876543213",
        credit_account_name="PT. MEGA FINANCE",
        credit_account_curr="JPY",
        nama_bank_tujuan="BANK MEGA",
        amount_curr="JPY",
        amount_trx="5000000",
        fee_curr="IDR",
        fee_trx="25000",
        total_debit="5025000",
        total_debit_curr="IDR",
        no_reff="RMS004",
        berita="Pembelian JPY",
        mode_instruksi="ONLINE",
        tanggal_instruksi=TODAY,
        berita_tambahan=None,
        error_code="E04",
        error_desc="Channel error - service unavailable",
    ),
]


# ------------------------------------------------------------------
# Seed functions
# ------------------------------------------------------------------

def clear_seed_data(db: Session) -> None:
    """Hapus data seed sebelumnya berdasarkan prefix ticket_emx / deal_entry."""
    logger.info("Clearing existing seed data ...")

    deleted = db.query(Megabiz).filter(
        Megabiz.ticket_emx.like("EMXMB%")
    ).delete(synchronize_session=False)
    logger.info(f"  Deleted {deleted} Megabiz rows")

    deleted = db.query(Msmile).filter(
        Msmile.ticket_emx.like("EMXMS%")
    ).delete(synchronize_session=False)
    logger.info(f"  Deleted {deleted} M-Smile rows")

    deleted = db.query(Host).filter(
        Host.deal_entry.like("EMX%")
    ).delete(synchronize_session=False)
    logger.info(f"  Deleted {deleted} Host rows")

    db.commit()
    logger.info("Clear done.")


def seed_data(db: Session) -> None:
    """Insert sample data ke database."""
    logger.info("Seeding Host data ...")
    db.add_all(HOST_SAMPLES)
    db.flush()
    logger.info(f"  Inserted {len(HOST_SAMPLES)} Host rows")

    logger.info("Seeding Megabiz data ...")
    db.add_all(MEGABIZ_SAMPLES)
    db.flush()
    logger.info(f"  Inserted {len(MEGABIZ_SAMPLES)} Megabiz rows")

    logger.info("Seeding M-Smile data ...")
    db.add_all(MSMILE_SAMPLES)
    db.flush()
    logger.info(f"  Inserted {len(MSMILE_SAMPLES)} M-Smile rows")

    db.commit()
    logger.info("Seed complete.")


def print_summary() -> None:
    logger.info("=== Seed Summary ===")
    logger.info("Skenario yang di-seed:")
    logger.info("  [MegaBiz] EMXMB001 -> MISSING_IN_HOST     (ticket_emx tidak ada di Host deal_entry)")
    logger.info("  [MegaBiz] EMXMB002 -> FAILED_BOTH          (ticket_emx=deal_entry, host error)")
    logger.info("  [MegaBiz] EMXMB003 -> FAILED_CHANNEL_ONLY  (ticket_emx=deal_entry, host OK)")
    logger.info("  [MegaBiz] EMXMB004 -> FAILED_CHANNEL_ONLY  (ticket_emx=deal_entry, host OK)")
    logger.info("  [M-Smile] EMXMS001 -> MISSING_IN_HOST     (ticket_emx tidak ada di Host deal_entry)")
    logger.info("  [M-Smile] EMXMS002 -> FAILED_BOTH          (ticket_emx=deal_entry, host error)")
    logger.info("  [M-Smile] EMXMS003 -> FAILED_CHANNEL_ONLY  (ticket_emx=deal_entry, host OK)")
    logger.info("  [M-Smile] EMXMS004 -> FAILED_CHANNEL_ONLY  (ticket_emx=deal_entry, host OK)")
    logger.info("Run reconciliation: uv run main.py")


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Seed sample data untuk reconciliation testing")
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Hapus data seed sebelumnya sebelum insert"
    )
    args = parser.parse_args()

    db: Session = SessionLocal()
    try:
        if args.clear:
            clear_seed_data(db)

        seed_data(db)
        print_summary()

    except Exception as e:
        db.rollback()
        logger.error(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
