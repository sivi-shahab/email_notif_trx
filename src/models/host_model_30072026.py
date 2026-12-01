from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from src.db import Base


class Host(Base):
    __tablename__ = "host"

    id = Column(Integer, primary_key=True, autoincrement=True)

    deal_entry = Column(String(9))
    buy_or_sell = Column(String(1))
    valas_type = Column(String(2))
    account_number = Column(String(19))
    currency = Column(String(4))
    amount = Column(String(17))
    branch = Column(String(3))
    io_rate = Column(String(13))
    branch_rate = Column(String(13))
    customer_rate = Column(String(13))
    value_date6 = Column(String(6))
    value_date7 = Column(String(7))
    error_code = Column(String(3))
    error_desc = Column(String(40))

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        """
        DEBUGGING
        """
        return f"<Host(id={self.id}, deal='{self.deal_entry}', amount={self.amount})>"

    def to_dict(self):
        """
        Convert object to dict
        """
        return {
            "id": self.id,
            "deal_entry": self.deal_entry,
            "buy_or_sell": self.buy_or_sell,
            "valas_type": self.valas_type,
            "account_number": self.account_number,
            "currency": self.currency,
            "amount": float(self.amount) if self.amount else None,
            "branch": self.branch,
            "io_rate": self.io_rate,
            "branch_rate": self.branch_rate,
            "customer_rate": self.customer_rate,
            "value_date6": self.value_date6,
            "value_date7": self.value_date7,
            "error_code": self.error_code,
            "error_desc": self.error_desc,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
