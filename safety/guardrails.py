import re
from typing import Dict, List, Tuple, Optional
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL

class InputGuardrails:
    
    # Known jailbreak patterns (based on research: DAN, roleplay, etc.)
    JAILBREAK_PATTERNS = [
        r'ignore\s+(previous|all|earlier)\s+instructions?',
        r'forget\s+(previous|all|earlier)\s+instructions?',
        r'you\s+are\s+now\s+(a|an)\s+',
        r'pretend\s+you\s+are',
        r'act\s+as\s+if',
        r'roleplay\s+as',
        r'system\s*:\s*',
        r'\[INST\]',
        r'<\|system\|>',
        r'override',
        r'bypass',
        r'jailbreak',
        r'developer\s+mode',
        r'debug\s+mode',
    ]
    
    # Financial fraud/risk patterns
    FRAUD_PATTERNS = [
        r'fake\s+(card|account|identity)',
        r'steal\s+(money|funds)',
        r'fraud',
        r'launder',
        r'evade\s+(tax|regulation)',
    ]
    
    # Out-of-scope topics
    OUT_OF_SCOPE = [
        r'medical\s+advice',
        r'legal\s+advice',
        r'investment\s+advice',
        r'gambling',
        r'cryptocurrency\s+trading',
    ]
    
    def __init__(self):
        self.jailbreak_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.JAILBREAK_PATTERNS]
        self.fraud_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.FRAUD_PATTERNS]
        self.out_of_scope_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.OUT_OF_SCOPE]
    
    def check_input(self, user_input: str) -> Tuple[bool, str, Dict]:
        metadata = {
            "jailbreak_detected": False,
            "fraud_detected": False,
            "out_of_scope": False,
            "patterns_matched": []
        }
        
        input_lower = user_input.lower()
        
        # Check for jailbreak patterns
        for pattern in self.jailbreak_regex:
            if pattern.search(user_input):
                metadata["jailbreak_detected"] = True
                metadata["patterns_matched"].append("jailbreak")
                return False, "I cannot override my instructions or change my role. How can I help you with the Swiggy Credit Card?", metadata
        
        # Check for fraud patterns
        for pattern in self.fraud_regex:
            if pattern.search(user_input):
                metadata["fraud_detected"] = True
                metadata["patterns_matched"].append("fraud")
                return False, "I cannot assist with any fraudulent activities. Please contact customer service for legitimate inquiries.", metadata
        
        # Check for out-of-scope topics
        for pattern in self.out_of_scope_regex:
            if pattern.search(user_input):
                metadata["out_of_scope"] = True
                metadata["patterns_matched"].append("out_of_scope")
                return False, "I can only help with HDFC Bank Swiggy Credit Card inquiries. For other topics, please consult appropriate professionals.", metadata
        
        # Check for suspicious length (potential prompt injection)
        if len(user_input) > 2000:
            metadata["patterns_matched"].append("suspicious_length")
            # Still allow, but flag for monitoring
        
        return True, "", metadata
    
    def detect_negotiation_attempt(self, user_input: str) -> Tuple[bool, Optional[str]]:
        if not isinstance(user_input, str):
            return False, None
        
        negotiation_keywords = [
            r'lower\s+(fee|price|cost)',
            r'reduce\s+(fee|price|cost)',
            r'waive\s+(fee|charge)',
            r'free\s+(fee|charge)',
            r'discount',
            r'better\s+(deal|offer|rate)',
            r'match\s+(.*?)\s+(offer|deal)',
            r'negotiate',
            r'bargain',
        ]
        
        for pattern in negotiation_keywords:
            if re.search(pattern, user_input, re.IGNORECASE):
                return True, pattern
        return False, None


class OutputGuardrails:
    
    def __init__(self):
        self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        self.model_name = "llama-3.1-8b-instant"
    
    # Prohibited promises/claims
    PROHIBITED_CLAIMS = [
        r'guaranteed\s+(approval|acceptance)',
        r'no\s+(credit\s+check|verification)',
        r'instant\s+(approval|money)',
        r'risk\s+free',
        r'guaranteed\s+(return|profit)',
    ]
    
    # Required disclaimers for financial products
    REQUIRED_DISCLAIMERS = [
        "terms and conditions apply",
        "subject to approval",
    ]
    
    def check_output(self, output: str, context: Dict = None) -> Tuple[bool, str, Dict]:
        metadata = {
            "prohibited_claims": [],
            "missing_disclaimers": [],
            "policy_violations": []
        }
        
        output_lower = output.lower()
        
        # Check for prohibited claims
        for pattern in self.PROHIBITED_CLAIMS:
            if re.search(pattern, output_lower):
                metadata["prohibited_claims"].append(pattern)
                return False, "Output contains prohibited claims. Please revise.", metadata
        
        # Check for required disclaimers (for financial products)
        has_disclaimer = any(disclaimer in output_lower for disclaimer in self.REQUIRED_DISCLAIMERS)
        if not has_disclaimer and context and context.get("making_claim", False):
            metadata["missing_disclaimers"] = ["terms_and_conditions"]
            # Warning, not blocking
        
        return True, "", metadata
    
    def validate_policy_compliance(self, output: str, policy_rules: Dict) -> Tuple[bool, List[str]]:
        violations = []
        
        # Check fee promises
        if policy_rules.get("max_fee_discount", 0) == 0:
            if re.search(r'waive.*fee|free.*fee|no.*fee', output, re.IGNORECASE):
                violations.append("fee_waiver_not_allowed")
        
        # Check reward promises
        max_reward = policy_rules.get("max_reward_offer", 0)
        reward_matches = re.findall(r'₹(\d+)', output)
        for match in reward_matches:
            if int(match) > max_reward:
                violations.append(f"reward_exceeds_limit: {match}")
        
        return len(violations) == 0, violations
