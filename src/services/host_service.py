from typing import Any, Dict

from loguru import logger
from sqlalchemy.orm import Session

from src.models.host_model import Host

class HostService:
    @staticmethod
    def get_trx_host_by_deal_entry(
        db: Session,
        deal_entry: str
    ) -> Dict[str, Any]|None:
        """
        Get failed Megabizz transactions within datetime range.

        Args:
            db: Database session
            deal_entry : Deal number of transaction

        Returns:
            List of failed transactions
        """
        try:

            result = db.query(Host).filter(
                            Host.deal_entry == deal_entry
                    ).first()

            if result:
                logger.info(f"Found host with deal_entry={deal_entry}")
                return result.to_dict()
            else:
                logger.warning(f"No host found with deal_entry={deal_entry}")
                return None
        except Exception as e:
            logger.error(f"Error fetching Host transactions: {e}")
            raise
