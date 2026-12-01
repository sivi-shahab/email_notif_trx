from sqlalchemy import Column, Integer, String, Numeric, DateTime, func
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from src.db import Base


class Host(Base):
    __tablename__ = "current_emxrjcpf"

    id = Column(Integer, primary_key=True, autoincrement=True)

    deal_entry = Column(String(9))
    buy_or_sell = Column(String(1))
    valas_type = Column(String(2))
    account_number = Column(Numeric(19, 0))
    currency = Column(String(4))
    amount = Column(Numeric(19, 2))
    branch = Column(Integer)
    io_rate = Column(Numeric(20, 7))
    branch_rate = Column(Numeric(20, 7))
    customer_rate = Column(Numeric(20, 7))
    value_date6 = Column(Integer)
    value_date7 = Column(Integer)
    error_code = Column(Integer)
    error_desc = Column(String(40))

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<Host(id={self.id}, deal='{self.deal_entry}', amount={self.amount})>"

    def to_dict(self):
        """
        Convert object to dict
        """
        return {
            "id": self.id,
            "deal_entry": self.emxrdeln,
            "buy_or_sell": self.emxrbysl,
            "valas_type": self.emxrprod,
            "account_number": int(self.emxracno) if self.emxracno is not None else None,
            "currency": self.emxrcycd,
            "amount": float(self.emxramnt) if self.emxramnt is not None else None,
            "branch": self.emxrbrcd,
            "io_rate": float(self.emxriort) if self.emxriort is not None else None,
            "branch_rate": float(self.emxrbrrt) if self.emxrbrrt is not None else None,
            "customer_rate": float(self.emxrcsrt) if self.emxrcsrt is not None else None,
            "value_date6": self.emxrvdt6,
            "value_date7": self.emxrvdt7,
            "error_code": self.emxrercd,
            "error_desc": self.emxrerds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            }


        # return {
        #     "id": self.id,
        #     "deal_entry": self.deal_entry, #emxrdeln
        #     "buy_or_sell": self.buy_or_sell, #emxrbysl
        #     "valas_type": self.valas_type, #emxrprod
        #     "account_number": int(self.account_number) if self.account_number is not None else None, #emxracno
        #     "currency": self.currency, #emxrcycd
        #     "amount": float(self.amount) if self.amount is not None else None, #emxramnt
        #     "branch": self.branch, #emxrbrcd
        #     "io_rate": float(self.io_rate) if self.io_rate is not None else None, #emxriort
        #     "branch_rate": float(self.branch_rate) if self.branch_rate is not None else None, #emxrbrrt
        #     "customer_rate": float(self.customer_rate) if self.customer_rate is not None else None, #emxrcsrt
        #     "value_date6": self.value_date6, #emxrvdt6
        #     "value_date7": self.value_date7, #emxrvdt7
        #     "error_code": self.error_code, #emxrercd
        #     "error_desc": self.error_desc, #emxrerds
        #     "created_at": self.created_at.isoformat() if self.created_at else None,
        #     "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        # }