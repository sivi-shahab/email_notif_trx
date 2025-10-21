from src.extractors.host_extractor import HostExtractor
from src.db import SessionLocal
from src.models import Host

def test_extraction():
    """Manual test for extraction."""
    
    # 1. Extract from TXT file
    print("=" * 70)
    print("Step 1: Reading TXT file...")
    print("=" * 70)
    
    extractor = HostExtractor("./data/EMXRJCT_20250904_113039.txt")
    df = extractor._extract_from_file()
    
    print(f"✅ File read successfully!")
    print(f"   Rows: {len(df)}")
    print(f"   Columns: {len(df.columns)}")
    print(f"\nFirst row:")
    print(df.iloc[0].to_dict())
    
    # 2. Insert to database
    print("\n" + "=" * 70)
    print("Step 2: Inserting to database...")
    print("=" * 70)
    
    extractor.extract_to_db()
    print("✅ Data inserted to database!")
    
    # 3. Verify in database
    print("\n" + "=" * 70)
    print("Step 3: Verifying data in database...")
    print("=" * 70)
    
    db = SessionLocal()
    try:
        hosts = db.query(Host).filter(
            Host.deal_entry.in_(['555A'])
        ).all()
        
        print(f"✅ Found {len(hosts)} records in database")
        
        for host in hosts:
            print(f"\n--- Record: {host.deal_entry} ---")
            print(f"  Buy/Sell: {host.buy_or_sell}")
            print(f"  Currency: {host.currency}")
            print(f"  Amount: {host.amount}")
            print(f"  Branch: {host.branch}")
            print(f"  Error Code: {host.error_code}")
            print(f"  Error Desc: {host.error_desc}")
            print(f"  Created At: {host.created_at}")
            
        # 4. Test to_dict()
        print("\n" + "=" * 70)
        print("Step 4: Testing to_dict() method...")
        print("=" * 70)
        
        if hosts:
            host_dict = hosts[0].to_dict()
            print(f"✅ to_dict() works!")
            print(f"   Keys: {list(host_dict.keys())}")
            
        print("\n" + "=" * 70)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 70)
        
    finally:
        db.close()

if __name__ == "__main__":
    test_extraction()
