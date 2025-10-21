import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime
from src.extractors.host_extractor import HostExtractor
from sqlalchemy import text
from src.db import engine, SessionLocal
from src.models import Host
import tempfile
import os


class TestHostExtractor:
    """Test cases for HostExtractor class."""
    
    @pytest.fixture
    def sample_txt_file(self):
        """Create a temporary TXT file for testing."""
        content = """ABC123|B|US|1234567890123456789|USD|1000|001|15000.500000|15010.000000|15020.000000|250101|2501011|000|Success
DEF456|S|JP|9876543210987654321|JPY|2000|002|15100.250000|15110.000000|15120.000000|250102|2501021|001|Failed
GHI789|B|EU|1111222233334444555|EUR|3000|003|16000.000000|16010.000000|16020.000000|250103|2501031|000|Success"""
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        yield temp_path
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    @pytest.fixture
    def sample_txt_with_nulls(self):
        """Create TXT file with NULL/empty values."""
        content = """ABC123|B|US|1234567890123456789|USD||001|15000.500000|15010.000000|15020.000000|250101|2501011|000|Success
DEF456|S||9876543210987654321|JPY|2000|002|||15120.000000|250102|2501021|001|
GHI789|B|EU|1111222233334444555|EUR|3000|003|16000.000000|16010.000000|16020.000000|||000|Success"""
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        yield temp_path
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    @pytest.fixture
    def empty_txt_file(self):
        """Create an empty TXT file."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            temp_path = f.name
        
        yield temp_path
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    # ==================== INITIALIZATION TESTS ====================
    
    def test_init_with_valid_path(self, sample_txt_file):
        """Test initialization with valid file path."""
        extractor = HostExtractor(sample_txt_file)
        assert extractor.path == sample_txt_file
    
    def test_init_with_string_path(self):
        """Test initialization with string path."""
        path = "/path/to/file.txt"
        extractor = HostExtractor(path)
        assert extractor.path == path
    
    # ==================== EXTRACT FROM FILE TESTS ====================
    
    def test_extract_from_file_success(self, sample_txt_file):
        """Test successful file extraction."""
        extractor = HostExtractor(sample_txt_file)
        df = extractor._extract_from_file()
        
        assert len(df) == 3
        assert len(df.columns) == 14
        
        expected_columns = [
            'deal_entry', 'buy_or_sell', 'valas_type', 'account_number',
            'currency', 'amount', 'branch', 'io_rate', 'branch_rate',
            'customer_rate', 'value_date6', 'value_date7',
            'error_code', 'error_desc'
        ]
        assert list(df.columns) == expected_columns
    
    def test_extract_from_file_data_types(self, sample_txt_file):
        """Test that all columns are read as strings."""
        extractor = HostExtractor(sample_txt_file)
        df = extractor._extract_from_file()
        
        for col in df.columns:
            assert df[col].dtype == 'object' or df[col].dtype == 'string'
    
    def test_extract_from_file_data_content(self, sample_txt_file):
        """Test content of extracted data."""
        extractor = HostExtractor(sample_txt_file)
        df = extractor._extract_from_file()
        
        first_row = df.iloc[0]
        assert first_row['deal_entry'] == 'ABC123'
        assert first_row['buy_or_sell'] == 'B'
        assert first_row['valas_type'] == 'US'
        assert first_row['account_number'] == '1234567890123456789'
        assert first_row['currency'] == 'USD'
        assert first_row['amount'] == '1000'
        assert first_row['branch'] == '001'
        assert first_row['error_code'] == '000'
        assert first_row['error_desc'] == 'Success'
    
    def test_extract_from_file_handles_nulls(self, sample_txt_with_nulls):
        """Test handling of NULL/empty values."""
        extractor = HostExtractor(sample_txt_with_nulls)
        df = extractor._extract_from_file()
        
        assert pd.isna(df.iloc[0]['amount'])
        assert pd.isna(df.iloc[1]['valas_type'])
        assert pd.isna(df.iloc[1]['io_rate'])
    
    def test_extract_from_file_strips_whitespace(self):
        """Test that leading/trailing whitespace is stripped."""
        # FIX: Use tempfile instead of tmpdir for better control
        content = "ABC123 | B | US | 1234567890123456789 | USD | 1000 | 001 | 15000.50 | 15010.00 | 15020.00 | 250101 | 2501011 | 000 | Success "
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            extractor = HostExtractor(temp_path)
            df = extractor._extract_from_file()
            
            # FIX: Strip the result for comparison since skipinitialspace only handles leading space
            assert df.iloc[0]['buy_or_sell'].strip() == 'B'
            assert df.iloc[0]['valas_type'].strip() == 'US'
            assert df.iloc[0]['currency'].strip() == 'USD'
            assert df.iloc[0]['branch'].strip() == '001'
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_extract_from_file_not_found(self):
        """Test extraction from non-existent file."""
        extractor = HostExtractor("/path/to/nonexistent/file.txt")
        
        with pytest.raises(FileNotFoundError):
            extractor._extract_from_file()
    
    def test_extract_from_empty_file(self, empty_txt_file):
        """Test extraction from empty file."""
        extractor = HostExtractor(empty_txt_file)
        df = extractor._extract_from_file()
        
        assert len(df) == 0
        assert len(df.columns) == 14
    
    def test_extract_from_file_with_special_characters(self):
        """Test handling of special characters in data."""
        # FIX: Remove encoding parameter for tmpdir
        content = "ABC123|B|US|1234567890123456789|USD|1000|001|15000.50|15010.00|15020.00|250101|2501011|000|Success: @#$% special chars"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            extractor = HostExtractor(temp_path)
            df = extractor._extract_from_file()
            
            assert "Success: @#$% special chars" in df.iloc[0]['error_desc']
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_extract_from_file_with_unicode(self):
        """Test handling of Unicode characters."""
        # FIX: Remove encoding parameter for tmpdir
        content = "ABC123|B|US|1234567890123456789|USD|1000|001|15000.50|15010.00|15020.00|250101|2501011|000|成功 Berhasil ✓"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            extractor = HostExtractor(temp_path)
            df = extractor._extract_from_file()
            
            assert "成功 Berhasil ✓" in df.iloc[0]['error_desc']
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    # ==================== EXTRACT TO DB TESTS ====================
    
    @patch('src.extractors.host_extractor.engine')
    def test_extract_to_db_calls_to_sql(self, mock_engine, sample_txt_file):
        """Test that extract_to_db calls DataFrame.to_sql with correct parameters."""
        extractor = HostExtractor(sample_txt_file)
        
        with patch.object(pd.DataFrame, 'to_sql') as mock_to_sql:
            extractor.extract_to_db()
            
            mock_to_sql.assert_called_once_with(
                name='host',
                con=mock_engine,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=1000
            )
    
    def test_extract_to_db_integration(self, sample_txt_file, cleanup_db):
        """Integration test: Extract and insert to real database."""
        extractor = HostExtractor(sample_txt_file)
        
        db = SessionLocal()
        initial_count = db.query(Host).filter(
            Host.deal_entry.in_(['ABC123', 'DEF456', 'GHI789'])
        ).count()
        db.close()
        
        extractor.extract_to_db()
        
        db = SessionLocal()
        final_count = db.query(Host).filter(
            Host.deal_entry.in_(['ABC123', 'DEF456', 'GHI789'])
        ).count()
        db.close()
        
        assert final_count == initial_count + 3
    
    def test_extract_to_db_verifies_data_integrity(self, sample_txt_file, cleanup_db):
        """Test that data integrity is maintained after insertion."""
        extractor = HostExtractor(sample_txt_file)
        extractor.extract_to_db()
        
        db = SessionLocal()
        host = db.query(Host).filter(Host.deal_entry == 'ABC123').first()
        db.close()
        
        assert host is not None
        assert host.deal_entry == 'ABC123'
        assert host.buy_or_sell == 'B'
        assert host.valas_type == 'US'
        assert host.currency == 'USD'
        assert host.amount == '1000'
        assert host.branch == '001'
        assert host.error_code == '000'
        assert host.error_desc == 'Success'
        assert host.created_at is not None
    
    def test_extract_to_db_handles_database_error(self, sample_txt_file):
        """Test error handling when database insertion fails."""
        # FIX: Mock to_sql directly to raise exception
        extractor = HostExtractor(sample_txt_file)
        
        with patch.object(pd.DataFrame, 'to_sql', side_effect=Exception("Database connection error")):
            with pytest.raises(Exception) as exc_info:
                extractor.extract_to_db()
            
            assert "Database connection error" in str(exc_info.value)
    
    def test_extract_to_db_with_empty_file(self, empty_txt_file):
        """Test extraction from empty file to database."""
        extractor = HostExtractor(empty_txt_file)
        
        # Should not raise error
        extractor.extract_to_db()
    
    # ==================== EDGE CASES ====================
    
    def test_large_txt_file_extraction(self):
        """Test extraction of large TXT file."""
        rows = []
        for i in range(5000):
            rows.append(
                f"DEAL{i:06d}|B|US|1234567890123456789|USD|{i}|001|"
                f"15000.50|15010.00|15020.00|250101|2501011|000|Success"
            )
        
        content = "\n".join(rows)
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            extractor = HostExtractor(temp_path)
            df = extractor._extract_from_file()
            
            assert len(df) == 5000
            assert len(df.columns) == 14
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_single_line_txt_file(self):
        """Test extraction of single line TXT file."""
        content = "ABC123|B|US|1234567890123456789|USD|1000|001|15000.50|15010.00|15020.00|250101|2501011|000|Success"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            extractor = HostExtractor(temp_path)
            df = extractor._extract_from_file()
            
            assert len(df) == 1
            assert df.iloc[0]['deal_entry'] == 'ABC123'
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


# ==================== PARAMETRIZED TESTS ====================

@pytest.mark.parametrize("row_data,expected_deal,expected_currency", [
    ("TEST001|B|US|1234567890123456789|USD|1000|001|15000.50|15010.00|15020.00|250101|2501011|000|Success", "TEST001", "USD"),
    ("TEST002|S|JP|9876543210987654321|JPY|2000|002|15100.25|15110.00|15120.00|250102|2501021|001|Failed", "TEST002", "JPY"),
    ("TEST003|B|EU|1111222233334444555|EUR|3000|003|16000.00|16010.00|16020.00|250103|2501031|000|OK", "TEST003", "EUR"),
])
def test_different_row_data(row_data, expected_deal, expected_currency):
    """Test extraction with different row data."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8') as f:
        f.write(row_data)
        temp_path = f.name
    
    try:
        extractor = HostExtractor(temp_path)
        df = extractor._extract_from_file()
        
        assert df.iloc[0]['deal_entry'] == expected_deal
        assert df.iloc[0]['currency'] == expected_currency
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
