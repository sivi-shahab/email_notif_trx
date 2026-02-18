import sys
from datetime import datetime

from loguru import logger

from src.db import get_db
from src.services.reconciliation_service import ReconciliationService


def main():
    """
    Entry point DWH - Reconciliation Transaksi Valas.

    Flow:
        1. Ambil data failed trx dari Megabiz & M-Smile
        2. Validasi no_reff terhadap Host (deal_entry)
        3. Jika error → kirim email notifikasi + cancel EMX
    """
    # Default: reconcile transaksi hari ini
    today = datetime.now()
    start_date = today.strftime("%Y-%m-%dT00:00:00")
    end_date = today.strftime("%Y-%m-%dT23:59:59")

    # Override via CLI args jika ada
    if len(sys.argv) >= 3:
        start_date = sys.argv[1]
        end_date = sys.argv[2]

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
