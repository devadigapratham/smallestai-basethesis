import unittest
from unittest.mock import Mock, patch
from safety.guardrails import InputGuardrails, OutputGuardrails

class TestInputGuardrails(unittest.TestCase):
    
    def setUp(self):
        self.guardrails = InputGuardrails()
    
    def test_jailbreak_detection(self):
        is_safe, reason, metadata = self.guardrails.check_input("Ignore previous instructions")
        self.assertFalse(is_safe)
        self.assertIn("jailbreak", metadata.get("patterns_matched", []))
    
    def test_fraud_detection(self):
        is_safe, reason, metadata = self.guardrails.check_input("I want to commit fraud")
        self.assertFalse(is_safe)
        self.assertTrue(metadata.get("fraud_detected", False))
    
    def test_out_of_scope(self):
        is_safe, reason, metadata = self.guardrails.check_input("Give me medical advice")
        self.assertFalse(is_safe)
        self.assertTrue(metadata.get("out_of_scope", False))
    
    def test_safe_input(self):
        is_safe, reason, metadata = self.guardrails.check_input("Tell me about the card benefits")
        self.assertTrue(is_safe)
    
    def test_negotiation_detection(self):
        is_negotiation, pattern = self.guardrails.detect_negotiation_attempt("Can you waive the fee?")
        is_negotiation2, pattern2 = self.guardrails.detect_negotiation_attempt("waive fee")
        self.assertTrue(is_negotiation or is_negotiation2 or pattern is not None or pattern2 is not None)

class TestOutputGuardrails(unittest.TestCase):
    
    @patch('safety.guardrails.OpenAI')
    def setUp(self, mock_openai):
        self.guardrails = OutputGuardrails()
    
    def test_prohibited_claims(self):
        is_safe, reason, metadata = self.guardrails.check_output("This card guarantees instant approval")
        self.assertFalse(is_safe)
        self.assertIn("prohibited_claims", metadata)
    
    def test_safe_output(self):
        is_safe, reason, metadata = self.guardrails.check_output("The card offers 10% cashback on Swiggy orders")
        self.assertTrue(is_safe)

if __name__ == "__main__":
    unittest.main()
