from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from src.db import Base


class Megabiz(Base):
    __tablename__ = 'megabiz'

    tanggal_trx = Column(DateTime)
    nama_perusahaan = Column(String)
    id_transaksi = Column(String)
    no_dokumen = Column(String)
    ticket_emx = Column(String, primary_key=True)
    tipe_transaksi = Column(String) #ch_typ_1_nm
    debit_account_no = Column(String) #debit_acct_no
    debit_account_name = Column(String) #debit_acct_nm
    debit_account_curr = Column(String) #debit_acct_ccy_cd
    credit_account_no = Column(String) #crdct_acct_no
    credit_account_name = Column(String) ##crdct_acct_nm
    credit_account_curr = Column(String) #crdct_acct_ccy_cd
    nama_bank_tujuan = Column(String) #
    amount_curr = Column(String)
    amount_trx = Column(String) #trx_amt
    fee_curr = Column(String)
    fee_trx = Column(String)
    total_debit = Column(String)
    total_debit_curr = Column(String)
    no_reff = Column(String) #trx_ref_no
    berita = Column(String)
    mode_instruksi = Column(String)
    tanggal_instruksi = Column(String)
    berita_tambahan = Column(String)
    error_code = Column(String)
    error_desc = Column(String)

    def __repr__(self):
        return f"<Megabiz(id={self.ticket_emx}, debit_account_no={self.debit_account_no}, amount_trx={self.amount_trx})>"

    def to_dict(self):
        return {
            "tanggal_trx":self.tanggal_trx,
            "nama_perusahaan":self.nama_perusahaan,
            "id_transaksi":self.id_transaksi,
            "no_dokumen":self.no_dokumen,
            "ticket_emx":self.ticket_emx,
            "tipe_transaksi":self.tipe_transaksi,
            "debit_account_no":self.debit_account_no,
            "debit_account_name":self.debit_account_name,
            "debit_account_curr":self.debit_account_curr,
            "credit_account_no":self.credit_account_no,
            "credit_account_name":self.credit_account_name,
            "credit_account_curr":self.credit_account_curr,
            "nama_bank_tujuan":self.nama_bank_tujuan,
            "amount_curr":self.amount_curr,
            "amount_trx":self.amount_trx,
            "fee_curr":self.fee_curr,
            "fee_trx":self.fee_trx,
            "total_debit":self.total_debit,
            "total_debit_curr":self.total_debit_curr,
            "no_reff":self.no_reff,
            "berita":self.berita,
            "mode_instruksi":self.mode_instruksi,
            "tanggal_instruksi":self.tanggal_instruksi,
            "berita_tambahan":self.berita_tambahan,
            "error_code":self.error_code,
            "error_desc":self.error_desc
        }
