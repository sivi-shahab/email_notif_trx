import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import pytest
from sqlalchemy import text
from src.db import SessionLocal, engine
from src.models import Base


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """
    Setup test database tables before running tests.
    Runs once per test session.
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    yield
    
    # Optional: Drop all tables after all tests
    # Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """
    Provide a database session for tests.
    Automatically rolls back after each test.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
def cleanup_db():
    """
    Cleanup database after tests.
    Use this fixture for tests that insert data.
    """
    yield
    
    # Clean up test data
    db = SessionLocal()
    try:
        # Delete test records
        db.execute(
            text(
                "DELETE FROM host WHERE deal_entry LIKE 'TEST%' "
                "OR deal_entry IN ('ABC123', 'DEF456', 'GHI789', 'DEAL%')"
            )
        )
        db.commit()
    except Exception as e:
        print(f"Cleanup error: {e}")
        db.rollback()
    finally:
        db.close()


@pytest.fixture
def clean_host_table():
    """
    Completely clean the host table before and after test.
    Use with caution - only for isolated tests.
    """
    db = SessionLocal()
    try:
        # Clean before test
        db.execute(text("TRUNCATE TABLE host RESTART IDENTITY CASCADE"))
        db.commit()
    except Exception as e:
        print(f"Pre-cleanup error: {e}")
        db.rollback()
    finally:
        db.close()
    
    yield
    
    # Clean after test
    db = SessionLocal()
    try:
        db.execute(text("TRUNCATE TABLE host RESTART IDENTITY CASCADE"))
        db.commit()
    except Exception as e:
        print(f"Post-cleanup error: {e}")
        db.rollback()
    finally:
        db.close()


@pytest.fixture
def sample_host_data():
    """
    Provide sample host data for testing.
    """
    return {
        'deal_entry': 'TEST001',
        'buy_or_sell': 'B',
        'valas_type': 'US',
        'account_number': '1234567890123456789',
        'currency': 'USD',
        'amount': '1000',
        'branch': '001',
        'io_rate': '15000.500000',
        'branch_rate': '15010.000000',
        'customer_rate': '15020.000000',
        'value_date6': '250101',
        'value_date7': '2501011',
        'error_code': '000',
        'error_desc': 'Success'
    }


@pytest.fixture
def create_sample_host(db_session, sample_host_data):
    """
    Create a sample host record in database.
    Automatically cleaned up after test.
    """
    from src.models import Host
    
    host = Host(**sample_host_data)
    db_session.add(host)
    db_session.commit()
    db_session.refresh(host)
    
    yield host
    
    # Cleanup
    db_session.delete(host)
    db_session.commit()


# Optional: Configure pytest markers
def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "database: mark test that requires database"
    )


# Optional: Pytest hooks for better output
def pytest_collection_modifyitems(config, items):
    """
    Automatically add markers based on test characteristics.
    """
    for item in items:
        # Mark tests with 'integration' in name
        if "integration" in item.nodeid.lower():
            item.add_marker(pytest.mark.integration)
        
        # Mark tests that use cleanup_db fixture
        if "cleanup_db" in item.fixturenames or "db_session" in item.fixturenames:
            item.add_marker(pytest.mark.database)


# Optional: Print test session info
@pytest.fixture(scope="session", autouse=True)
def test_session_info():
    """Print test session information."""
    print("\n" + "="*70)
    print("Starting Test Session")
    print("="*70)
    
    yield
    
    print("\n" + "="*70)
    print("Test Session Completed")
    print("="*70)
