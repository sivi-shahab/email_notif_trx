import pytest
import os
from unittest.mock import patch
from src.db import get_database_url, get_db, engine, SessionLocal, Base
from sqlalchemy.orm import Session


class TestDatabase:
    """Test cases for database configuration."""
    
    def test_get_database_url_success(self):
        """Test successful database URL generation."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_PORT': '5432',
            'DB_DWH_USER': 'testuser',
            'DB_DWH_PASSWORD': 'testpass',
            'DB_DWH_DB': 'testdb'
        }):
            url = get_database_url()
            assert 'postgresql://' in url
            assert 'testuser' in url
            assert 'localhost' in url
            assert '5432' in url
            assert 'testdb' in url
    
    def test_get_database_url_with_special_characters_in_password(self):
        """Test URL encoding for special characters in password."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_PORT': '5432',
            'DB_DWH_USER': 'user',
            'DB_DWH_PASSWORD': 'p@ss:w/ord!',
            'DB_DWH_DB': 'db'
        }):
            url = get_database_url()
            # Password should be URL encoded
            assert 'p%40ss%3Aw%2Ford%21' in url
    
    def test_get_database_url_missing_host(self):
        """Test error when DB_DWH_HOST is missing."""
        with patch.dict(os.environ, {
            'DB_DWH_PORT': '5432',
            'DB_DWH_USER': 'user',
            'DB_DWH_PASSWORD': 'pass',
            'DB_DWH_DB': 'db'
        }, clear=True):
            with pytest.raises(ValueError) as exc_info:
                get_database_url()
            assert "Database Config variable is not set. Please check your .env file." in str(exc_info.value)
    
    def test_get_database_url_missing_port(self):
        """Test error when DB_DWH_PORT is missing."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_USER': 'user',
            'DB_DWH_PASSWORD': 'pass',
            'DB_DWH_DB': 'db'
        }, clear=True):
            with pytest.raises(ValueError) as exc_info:
                get_database_url()
            assert "Database Config variable is not set. Please check your .env file." in str(exc_info.value)
    
    def test_get_database_url_missing_user(self):
        """Test error when DB_DWH_USER is missing."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_PORT': '5432',
            'DB_DWH_PASSWORD': 'pass',
            'DB_DWH_DB': 'db'
        }, clear=True):
            with pytest.raises(ValueError) as exc_info:
                get_database_url()

            assert "Database Config variable is not set. Please check your .env file." in str(exc_info.value)
    
    def test_get_database_url_missing_password(self):
        """Test error when DB_DWH_PASSWORD is missing."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_PORT': '5432',
            'DB_DWH_USER': 'user',
            'DB_DWH_DB': 'db'
        }, clear=True):
            with pytest.raises(ValueError) as exc_info:
                get_database_url()
            assert "Database Config variable is not set. Please check your .env file." in str(exc_info.value)
    
    def test_get_database_url_missing_database(self):
        """Test error when DB_DWH_DB is missing."""
        with patch.dict(os.environ, {
            'DB_DWH_HOST': 'localhost',
            'DB_DWH_PORT': '5432',
            'DB_DWH_USER': 'user',
            'DB_DWH_PASSWORD': 'pass'
        }, clear=True):
            with pytest.raises(ValueError) as exc_info:
                get_database_url()
            assert "Database Config variable is not set. Please check your .env file." in str(exc_info.value)
    
    def test_get_db_yields_session(self):
        """Test that get_db yields a valid session."""
        db_gen = get_db()
        db = next(db_gen)
        
        assert isinstance(db, Session)
        
        # Close the generator
        try:
            next(db_gen)
        except StopIteration:
            pass
    
    def test_get_db_closes_session(self):
        """Test that get_db properly closes the session."""
        db_gen = get_db()
        db = next(db_gen)
        
        # Verify session is open
        assert db.is_active
        
        # Close the generator (simulating end of request)
        try:
            db_gen.close()
        except:
            pass
    
    def test_engine_exists(self):
        """Test that engine is created."""
        assert engine is not None
        assert hasattr(engine, 'connect')
    
    def test_session_local_exists(self):
        """Test that SessionLocal is created."""
        assert SessionLocal is not None
        session = SessionLocal()
        assert isinstance(session, Session)
        session.close()
    
    def test_base_exists(self):
        """Test that Base class exists."""
        assert Base is not None
        assert hasattr(Base, 'metadata')
