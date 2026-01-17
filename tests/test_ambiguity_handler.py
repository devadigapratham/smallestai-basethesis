import unittest
from unittest.mock import patch
from safety.ambiguity_handler import AmbiguityHandler

class TestAmbiguityHandler(unittest.TestCase):
    
    @patch('safety.ambiguity_handler.OpenAI')
    def setUp(self, mock_openai):
        self.handler = AmbiguityHandler()
    
    def test_fee_ambiguity(self):
        is_ambiguous, amb_type, clarification = self.handler.detect_ambiguity("What about the fee?")
        self.assertTrue(is_ambiguous)
        self.assertEqual(amb_type, "fee_ambiguity")
        self.assertIsNotNone(clarification)
    
    def test_benefit_ambiguity(self):
        is_ambiguous, amb_type, clarification = self.handler.detect_ambiguity("Tell me about the benefits")
        self.assertTrue(is_ambiguous, f"Expected ambiguity detection, got is_ambiguous={is_ambiguous}, amb_type={amb_type}")
        if is_ambiguous:
            self.assertEqual(amb_type, "benefit_ambiguity")
    
    def test_specific_query(self):
        is_ambiguous, amb_type, clarification = self.handler.detect_ambiguity("What is the annual fee?")
        self.assertFalse(is_ambiguous)
    
    def test_generate_clarification(self):
        clarification = self.handler.generate_clarification("fee_ambiguity", "What about the fee?")
        self.assertIsNotNone(clarification)
        self.assertIn("fee", clarification.lower())

if __name__ == "__main__":
    unittest.main()
