import pandas as pd
from src.db import engine

class HostExtractor:
    def __init__(self,path: str):
        self.path = path

    def _extract_from_file(self):
        df = pd.read_csv(
            self.path,
            delimiter='|',
            encoding='utf-8',
            names=['deal_entry', 'buy_or_sell', 'valas_type', 'account_number', 
               'currency', 'amount', 'branch', 'io_rate', 'branch_rate',
               'customer_rate', 'value_date6', 'value_date7', 
               'error_code', 'error_desc'],
            skipinitialspace=True,
            na_values=['', 'NULL'],
            header=None,
            index_col=False,           
            dtype={
               'deal_entry':str,
               'buy_or_sell':str,
               'valas_type':str,
               'account_number':str, 
               'currency':str,
               'amount':str,
               'branch':str,
               'io_rate':str,
               'branch_rate':str,
               'customer_rate':str,
               'value_date6':str,
               'value_date7':str, 
               'error_code':str,
               'error_desc':str
            }
        )

        df = df.map(lambda x: x.strip() if isinstance(x, str) else x)
        return df
    def extract_to_db(self):
        df = self._extract_from_file()       
        df.to_sql(
            name='host',            
            con=engine,            
            if_exists='append',    
            index=False,           
            method='multi',        
            chunksize=1000
        )
