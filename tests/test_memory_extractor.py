import unittest
from unittest.mock import patch
from memory.extractor import MemoryExtractor

class TestMemoryExtractor(unittest.TestCase):
    
    @patch('memory.extractor.OpenAI')
    def setUp(self, mock_openai):
        self.extractor = MemoryExtractor()
    
    def test_parse_frequency(self):
        self.assertEqual(self.extractor._parse_frequency("3-4"), 3.5)
        self.assertEqual(self.extractor._parse_frequency("5"), 5.0)
        self.assertIsNone(self.extractor._parse_frequency(""))
    
    def test_parse_order_value(self):
        self.assertEqual(self.extractor._parse_order_value("₹300-400"), 350.0)
        self.assertEqual(self.extractor._parse_order_value("500"), 500.0)
        self.assertIsNone(self.extractor._parse_order_value(""))
    
    def test_compute_implications(self):
        facts = {
            "food_ordering_frequency": "3-4",
            "average_order_value": "₹300-400"
        }
        implications = self.extractor.compute_implications(facts)
        
        self.assertIn("weekly_swiggy_spend", implications)
        self.assertIn("monthly_swiggy_spend", implications)
        self.assertIn("annual_swiggy_spend", implications)
        self.assertIn("annual_cashback", implications)
        self.assertIn("value_proposition", implications)
        
        self.assertGreater(implications["annual_swiggy_spend"], 0)
        self.assertGreater(implications["annual_cashback"], 0)

if __name__ == "__main__":
    unittest.main()
