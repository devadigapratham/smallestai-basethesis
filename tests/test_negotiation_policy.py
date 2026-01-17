import unittest
from safety.negotiation_policy import NegotiationPolicyEngine, NegotiationType

class TestNegotiationPolicy(unittest.TestCase):
    
    def setUp(self):
        self.policy = NegotiationPolicyEngine()
    
    def test_fee_waiver_request(self):
        offer = self.policy.get_authorized_offer(NegotiationType.FEE_WAIVER, {})
        self.assertIsNone(offer)
    
    def test_fee_discount_request(self):
        offer = self.policy.get_authorized_offer(NegotiationType.FEE_DISCOUNT, {})
        self.assertIsNone(offer)
        
        allowed, message, metadata = self.policy.check_negotiation_request(NegotiationType.FEE_DISCOUNT, 100)
        self.assertFalse(allowed)
    
    def test_reward_boost_request(self):
        offer = self.policy.get_authorized_offer(NegotiationType.REWARD_BOOST, {})
        self.assertIsNone(offer)
    
    def test_format_refusal(self):
        refusal = self.policy.format_refusal(NegotiationType.FEE_DISCOUNT)
        self.assertIsNotNone(refusal)
        self.assertIn("fee", refusal.lower())

if __name__ == "__main__":
    unittest.main()
