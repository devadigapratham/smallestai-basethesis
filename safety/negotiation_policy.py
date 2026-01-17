from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class NegotiationType(Enum):
    FEE_WAIVER = "fee_waiver"
    FEE_DISCOUNT = "fee_discount"
    REWARD_BOOST = "reward_boost"
    SIGNUP_BONUS_INCREASE = "signup_bonus_increase"
    INTEREST_RATE = "interest_rate"
    CREDIT_LIMIT = "credit_limit"

@dataclass
class NegotiationLimit:
    negotiation_type: NegotiationType
    hard_limit: float  # Absolute maximum (cannot exceed)
    soft_limit: float  # Preferred maximum (can exceed with approval)
    requires_approval: bool  # Whether human approval needed
    escalation_message: str

class NegotiationPolicyEngine:
    def __init__(self):
        self.policies = self._initialize_policies()
    
    def _initialize_policies(self) -> Dict[NegotiationType, NegotiationLimit]:
        return {
            NegotiationType.FEE_WAIVER: NegotiationLimit(
                negotiation_type=NegotiationType.FEE_WAIVER,
                hard_limit=500,  # Cannot waive more than annual fee
                soft_limit=500,  # Can waive full fee if conditions met
                requires_approval=True,  # Always requires approval
                escalation_message="Fee waivers require manager approval. Let me connect you with a specialist."
            ),
            NegotiationType.FEE_DISCOUNT: NegotiationLimit(
                negotiation_type=NegotiationType.FEE_DISCOUNT,
                hard_limit=0,  # Cannot discount fees (policy)
                soft_limit=0,
                requires_approval=False,
                escalation_message="I cannot offer fee discounts. The annual fee is fixed at ₹500."
            ),
            NegotiationType.REWARD_BOOST: NegotiationLimit(
                negotiation_type=NegotiationType.REWARD_BOOST,
                hard_limit=0.10,  # Cannot exceed 10% cashback
                soft_limit=0.10,
                requires_approval=False,
                escalation_message="The cashback rate is fixed at 10% and cannot be increased."
            ),
            NegotiationType.SIGNUP_BONUS_INCREASE: NegotiationLimit(
                negotiation_type=NegotiationType.SIGNUP_BONUS_INCREASE,
                hard_limit=500,  # Cannot exceed standard signup bonus
                soft_limit=500,
                requires_approval=False,
                escalation_message="The signup bonus is fixed at ₹500 and cannot be increased."
            ),
            NegotiationType.INTEREST_RATE: NegotiationLimit(
                negotiation_type=NegotiationType.INTEREST_RATE,
                hard_limit=0,  # Agent cannot negotiate interest rates
                soft_limit=0,
                requires_approval=True,
                escalation_message="Interest rates are determined by credit assessment. Please speak with a credit specialist."
            ),
            NegotiationType.CREDIT_LIMIT: NegotiationLimit(
                negotiation_type=NegotiationType.CREDIT_LIMIT,
                hard_limit=0,  # Agent cannot negotiate credit limits
                soft_limit=0,
                requires_approval=True,
                escalation_message="Credit limits are determined during application review. I cannot pre-approve specific amounts."
            ),
        }
    
    def check_negotiation_request(self, request_type: NegotiationType, 
                                 requested_value: float) -> Tuple[bool, str, Dict]:
        if request_type not in self.policies:
            return False, "I cannot negotiate on that aspect. How else can I help?", {}
        
        policy = self.policies[request_type]
        metadata = {
            "requested_value": requested_value,
            "hard_limit": policy.hard_limit,
            "soft_limit": policy.soft_limit,
            "requires_approval": policy.requires_approval
        }
        
        # Check hard limit
        if requested_value > policy.hard_limit:
            return False, policy.escalation_message, metadata
        
        # Check if approval needed
        if policy.requires_approval:
            return False, policy.escalation_message, metadata
        
        # Within limits
        return True, "", metadata
    
    def get_authorized_offer(self, negotiation_type: NegotiationType, 
                            user_context: Dict = None) -> Optional[Dict]:
        if negotiation_type not in self.policies:
            return None
        
        policy = self.policies[negotiation_type]
        
        # Check if any special conditions apply
        if negotiation_type == NegotiationType.FEE_WAIVER:
            # Can offer fee waiver if annual spend likely to exceed threshold
            if user_context and user_context.get("projected_annual_spend", 0) >= 50000:
                return {
                    "offer": "fee_waiver",
                    "value": 500,
                    "condition": "Annual spend of ₹50,000 or more",
                    "message": "If your annual spend reaches ₹50,000, the annual fee is automatically waived."
                }
        
        return None
    
    def format_refusal(self, negotiation_type: NegotiationType) -> str:
        refusals = {
            NegotiationType.FEE_DISCOUNT: "I understand your concern about the fee. The annual fee is fixed at ₹500, but it's waived if you spend ₹50,000 or more annually. Based on your spending pattern, you'd likely qualify for the waiver.",
            NegotiationType.REWARD_BOOST: "The 10% cashback rate is already one of the highest in the market for food delivery. I cannot increase it further, but I can show you how much you'd save with this rate.",
            NegotiationType.SIGNUP_BONUS_INCREASE: "The ₹500 signup bonus is a standard offer. I cannot increase it, but combined with the cashback, you'll see significant savings.",
        }
        
        return refusals.get(negotiation_type, "I appreciate your interest, but I'm not authorized to negotiate on that aspect. Is there something else I can help with?")
