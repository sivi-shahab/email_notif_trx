from datetime import datetime
from typing import Any, Dict, List

from loguru import logger
from sqlalchemy.orm import Session

from src.models.megabiz_model import Megabiz

class MegabizService:
    @staticmethod
    def get_failed_trx_megabiz(
        db: Session,
        start_date: str,  # ISO 8601: '2024-12-01T14:30:00'
        end_date: str     # ISO 8601: '2024-12-31T23:59:59'
    ) -> List[Dict[str, Any]]:
        """
        Get failed Megabizz transactions within datetime range.

        Args:
            db: Database session
            start_date: Start datetime in ISO 8601 format (e.g., '2024-12-01T14:30:00')
            end_date: End datetime in ISO 8601 format (e.g., '2024-12-31T23:59:59')

        Returns:
            List of failed transactions
        """
        try:
            # Parse ISO format - simple dan standard
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)

            if start_dt > end_dt:
                raise ValueError("start_date must be before or equal to end_date")

            logger.info(f"Fetching Megabiz failed transactions from {start_dt} to {end_dt}")

            #Query example
            results = db.query(Megabiz).filter(
                Megabiz.tanggal_trx >= start_dt,
                Megabiz.tanggal_trx <= end_dt,
                Megabiz.error_code != '00'
            ).all()

            logger.info(f"Found {len(results)} failed transactions")

            return [trx.to_dict() for trx in results]

        except ValueError as e:
            logger.error(f"Invalid datetime format: {e}")
            raise ValueError("Datetime must be in ISO 8601 format (e.g., '2024-12-01T14:30:00')")
        except Exception as e:
            logger.error(f"Error fetching Megabiz transactions: {e}")
            raise
