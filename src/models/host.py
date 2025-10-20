from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.base import Base


class Host(Base):
    __tablename__ = "host"

    deal_entry = Column("Deal Entry",String(9))
    pipe = Column("Pipe",String(1))
    buy_or_sell = Column("Buy or Sell",String(1))
    pipe_2 = Column("Pipe2",String(1))
    valas_type = Column("Valas Type",String(2))
    pipe_3 = Column("Pipe3",String(1))
    account_number = Column("Account Number",String(19))
