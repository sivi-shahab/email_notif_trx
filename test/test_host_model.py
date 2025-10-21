import pytest
from datetime import datetime
from src.models.host_model import Host
from src.db import SessionLocal


class TestHostModel:
    """Test cases for Host model."""
    
    def test_host_repr(self):
        """Test __repr__ method."""
        host = Host(
            id=1,
            deal_entry='ABC123',
            amount='1000.50'
        )
        
        repr_str = repr(host)
        assert '<Host(' in repr_str
        assert 'id=1' in repr_str
        assert "deal='ABC123'" in repr_str
        assert 'amount=1000.50' in repr_str
    
    def test_host_to_dict_full_data(self):
        """Test to_dict() method with full data."""
        now = datetime.now()
        
        host = Host(
            id=1,
            deal_entry='ABC123',
            buy_or_sell='B',
            valas_type='US',
            account_number='1234567890123456789',
            currency='USD',
            amount='1000',
            branch='001',
            io_rate='15000.500000',
            branch_rate='15010.000000',
            customer_rate='15020.000000',
            value_date6='250101',
            value_date7='2501011',
            error_code='000',
            error_desc='Success',
            created_at=now
        )
        
        result = host.to_dict()
        
        assert result['id'] == 1
        assert result['deal_entry'] == 'ABC123'
        assert result['buy_or_sell'] == 'B'
        assert result['valas_type'] == 'US'
        assert result['account_number'] == '1234567890123456789'
        assert result['currency'] == 'USD'
        assert result['amount'] == 1000.0
        assert result['branch'] == '001'
        assert result['io_rate'] == '15000.500000'
        assert result['branch_rate'] == '15010.000000'
        assert result['customer_rate'] == '15020.000000'
        assert result['value_date6'] == '250101'
        assert result['value_date7'] == '2501011'
        assert result['error_code'] == '000'
        assert result['error_desc'] == 'Success'
        assert result['created_at'] is not None
    
    def test_host_to_dict_with_none_amount(self):
        """Test to_dict() with None amount."""
        host = Host(
            id=1,
            deal_entry='ABC123',
            amount=None
        )
        
        result = host.to_dict()
        assert result['amount'] is None
    
    def test_host_to_dict_with_none_created_at(self):
        """Test to_dict() with None created_at."""
        host = Host(
            id=1,
            deal_entry='ABC123',
            created_at=None
        )
        
        result = host.to_dict()
        assert result['created_at'] is None
    
    def test_host_to_dict_converts_amount_to_float(self):
        """Test that to_dict() converts amount string to float."""
        host = Host(
            id=1,
            deal_entry='ABC123',
            amount='2500.75'
        )
        
        result = host.to_dict()
        assert isinstance(result['amount'], float)
        assert result['amount'] == 2500.75
    
    def test_host_tablename(self):
        """Test that table name is correct."""
        assert Host.__tablename__ == 'host'
    
    def test_host_columns_exist(self):
        """Test that all columns exist in the model."""
        host = Host()
        
        assert hasattr(host, 'id')
        assert hasattr(host, 'deal_entry')
        assert hasattr(host, 'buy_or_sell')
        assert hasattr(host, 'valas_type')
        assert hasattr(host, 'account_number')
        assert hasattr(host, 'currency')
        assert hasattr(host, 'amount')
        assert hasattr(host, 'branch')
        assert hasattr(host, 'io_rate')
        assert hasattr(host, 'branch_rate')
        assert hasattr(host, 'customer_rate')
        assert hasattr(host, 'value_date6')
        assert hasattr(host, 'value_date7')
        assert hasattr(host, 'error_code')
        assert hasattr(host, 'error_desc')
        assert hasattr(host, 'created_at')
        assert hasattr(host, 'updated_at')
    
    @pytest.mark.database
    def test_host_create_and_retrieve(self, cleanup_db):
        """Integration test: Create and retrieve host from database."""
        db = SessionLocal()
        
        try:
            # Create host
            host = Host(
                deal_entry='TEST999',
                buy_or_sell='B',
                currency='USD',
                amount='1000'
            )
            db.add(host)
            db.commit()
            db.refresh(host)
            
            # Retrieve host
            retrieved = db.query(Host).filter(Host.deal_entry == 'TEST999').first()
            
            assert retrieved is not None
            assert retrieved.deal_entry == 'TEST999'
            assert retrieved.buy_or_sell == 'B'
            assert retrieved.currency == 'USD'
            assert retrieved.amount == '1000'
            assert retrieved.created_at is not None
            
        finally:
            db.close()
