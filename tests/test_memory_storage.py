import unittest
import os
import tempfile
from memory.storage import MemoryStorage, Session, Fact, Implication
from config import DB_PATH

class TestMemoryStorage(unittest.TestCase):
    
    def setUp(self):
        import tempfile
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from memory.storage import Base
        
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        
        self.engine = create_engine(f"sqlite:///{self.db_path}", echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        self.storage = MemoryStorage()
        self.storage.engine = self.engine
        self.storage.Session = self.Session
    
    def tearDown(self):
        os.unlink(self.temp_db.name)
    
    def test_create_session(self):
        test_user = f"test_user_{id(self)}"
        session_id = self.storage.create_session(test_user, 1, "Monday")
        self.assertIsInstance(session_id, int)
        self.assertGreater(session_id, 0)
    
    def test_store_fact(self):
        test_user = f"test_user_{id(self)}"
        session_id = self.storage.create_session(test_user, 1, "Monday")
        self.storage.store_fact(session_id, "location", "Bangalore")
        
        facts = self.storage.get_facts(test_user)
        location_facts = [f for f in facts if f["fact_type"] == "location"]
        self.assertGreaterEqual(len(location_facts), 1)
        self.assertEqual(location_facts[0]["value"], "Bangalore")
    
    def test_store_implication_numeric(self):
        test_user = f"test_user_{id(self)}"
        session_id = self.storage.create_session(test_user, 1, "Monday")
        self.storage.store_implication(session_id, "annual_swiggy_spend", 60000.0)
        
        implications = self.storage.get_implications(test_user)
        annual_spend = [impl for impl in implications if impl["implication_type"] == "annual_swiggy_spend"]
        self.assertEqual(len(annual_spend), 1)
        self.assertEqual(annual_spend[0]["calculated_value"], 60000.0)
    
    def test_store_implication_string(self):
        test_user = f"test_user_{id(self)}"
        session_id = self.storage.create_session(test_user, 1, "Monday")
        self.storage.store_implication(session_id, "value_proposition", "excellent", metadata={"test": "data"})
        
        implications = self.storage.get_implications(test_user)
        self.assertGreaterEqual(len(implications), 1)
        value_prop = [impl for impl in implications if impl["implication_type"] == "value_proposition"]
        self.assertEqual(len(value_prop), 1)
        self.assertEqual(value_prop[0]["calculated_value"], "excellent")
        self.assertIn("value", value_prop[0]["metadata"])
    
    def test_get_user_sessions(self):
        test_user = f"test_user_{id(self)}"
        self.storage.create_session(test_user, 1, "Monday")
        self.storage.create_session(test_user, 2, "Wednesday")
        
        sessions = self.storage.get_user_sessions(test_user)
        self.assertGreaterEqual(len(sessions), 2)
        session_numbers = [s["session_number"] for s in sessions]
        self.assertIn(1, session_numbers)
        self.assertIn(2, session_numbers)

if __name__ == "__main__":
    unittest.main()
