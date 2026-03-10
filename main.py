import argparse
from datetime import datetime, timedelta

from loguru import logger

from src.db import get_db
from src.services.reconciliation_service import ReconciliationService


def main():
    """
    Entry point DWH - Reconciliation Transaksi Valas.

    Flow:
        1. Ambil data failed trx dari Megabiz & M-Smile
        2. Validasi ticket_emx terhadap Host (deal_entry)
        3. Jika error → kirim email notifikasi + cancel EMX
    """
    parser = argparse.ArgumentParser(
        description="DWH Reconciliation - Transaksi Valas Gagal"
    )
    now = datetime.now()
    thirty_min_ago = now - timedelta(minutes=30)

    parser.add_argument(
        "--start-date",
        default=thirty_min_ago.strftime("%Y-%m-%dT%H:%M:%S"),
        help="Start datetime ISO 8601 (default: 30 menit lalu). Contoh: 2026-02-18T17:30:00",
    )
    parser.add_argument(
        "--end-date",
        default=now.strftime("%Y-%m-%dT%H:%M:%S"),
        help="End datetime ISO 8601 (default: sekarang). Contoh: 2026-02-18T18:00:00",
    )
    args = parser.parse_args()
    start_date = args.start_date
    end_date = args.end_date

    logger.info(f"DWH Reconciliation - Period: {start_date} to {end_date}")

    db_gen = get_db()
    db = next(db_gen)

    try:
        service = ReconciliationService(db=db)
        result = service.run(start_date=start_date, end_date=end_date)

        # Log summary
        for channel in ["megabiz", "msmile"]:
            summary = result.get(channel, {}).get("summary", {})
            logger.info(
                f"[{channel.upper()}] "
                f"Total failed: {summary.get('total_failed', 0)} | "
                f"Missing in host: {summary.get('missing_in_host', 0)} | "
                f"Email sent: {summary.get('email_sent', 0)} | "
                f"EMX cancelled: {summary.get('emx_cancelled', 0)} | "
                f"EMX cancel failed: {summary.get('emx_cancel_failed', 0)}"
            )

    except Exception as e:
        logger.error(f"Reconciliation failed: {e}")
        raise
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass


if __name__ == "__main__":
    main()
