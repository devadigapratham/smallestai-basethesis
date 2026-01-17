from typing import Dict, List, Optional
from memory.storage import MemoryStorage
from memory.semantic_store import SemanticStore
import time

class IntelligentRetriever:
    def __init__(self):
        self.storage = MemoryStorage()
        self.semantic_store = SemanticStore()
    
    def get_context_for_session(self, user_id: str, session_number: int, 
                                query: Optional[str] = None) -> Dict:
        start_time = time.time()
        
        # Get all previous sessions
        all_sessions = self.storage.get_user_sessions(user_id)
        previous_sessions = [s for s in all_sessions if s["session_number"] < session_number]
        
        if not previous_sessions:
            return {
                "synthesized_context": "",
                "facts": [],
                "implications": [],
                "retrieval_latency_ms": (time.time() - start_time) * 1000
            }
        
        # Get structured facts
        facts = self.storage.get_facts(user_id)
        
        # Get implications
        implications = self.storage.get_implications(user_id)
        
        # Get semantic context if query provided
        semantic_contexts = []
        if query:
            semantic_contexts = self.semantic_store.search_relevant_context(
                user_id, query, top_k=3
            )
        
        # Synthesize context
        synthesized = self._synthesize_context(facts, implications, semantic_contexts, session_number)
        
        latency = (time.time() - start_time) * 1000
        
        return {
            "synthesized_context": synthesized,
            "facts": facts,
            "implications": implications,
            "semantic_contexts": semantic_contexts,
            "retrieval_latency_ms": latency
        }
    
    def _synthesize_context(self, facts: List[Dict], implications: List[Dict],
                           semantic_contexts: List[Dict], session_number: int) -> str:
        # Group facts by type
        fact_dict = {}
        for fact in facts:
            fact_type = fact["fact_type"]
            if fact_type not in fact_dict:
                fact_dict[fact_type] = []
            fact_dict[fact_type].append(fact["value"])
        
        # Get latest implications
        impl_dict = {}
        for impl in implications:
            impl_type = impl["implication_type"]
            impl_dict[impl_type] = impl["calculated_value"]
        
        # Build synthesized context
        context_parts = []
        
        # Personal context
        if "location" in fact_dict:
            context_parts.append(f"Location: {fact_dict['location'][-1]}")
        if "work_status" in fact_dict:
            context_parts.append(f"Work: {fact_dict['work_status'][-1]}")
        if "living_situation" in fact_dict:
            context_parts.append(f"Living: {fact_dict['living_situation'][-1]}")
        
        # Spending context (synthesized, not verbatim)
        if "monthly_swiggy_spend" in impl_dict:
            monthly = impl_dict["monthly_swiggy_spend"]
            annual = impl_dict.get("annual_swiggy_spend", monthly * 12)
            context_parts.append(f"Spending pattern: ~₹{int(monthly)}/month on Swiggy (~₹{int(annual)}/year)")
        
        if "annual_cashback" in impl_dict:
            cashback = impl_dict["annual_cashback"]
            net_savings = impl_dict.get("net_annual_savings", cashback - 500)
            context_parts.append(f"Savings potential: ₹{int(cashback)} cashback/year, ₹{int(net_savings)} net after fees")
        
        if "fee_waiver_likely" in impl_dict and impl_dict.get("fee_waiver_likely"):
            context_parts.append("Fee waiver: Likely to qualify (spends exceed ₹50k/year)")
        
        # Financial mindset
        if "budget_conscious" in impl_dict and impl_dict["budget_conscious"]:
            context_parts.append("Financial mindset: Budget-conscious, values savings")
        
        if "financial_goals" in fact_dict:
            context_parts.append(f"Goals: {fact_dict['financial_goals'][-1]}")
        
        # Concerns
        if "concerns" in fact_dict:
            concerns = fact_dict["concerns"]
            if concerns and len(concerns) > 0:
                context_parts.append(f"Concerns: {', '.join(concerns[-1]) if isinstance(concerns[-1], list) else concerns[-1]}")
        
        # Current cards
        if "current_credit_cards" in fact_dict:
            cards = fact_dict["current_credit_cards"][-1]
            if cards and cards.lower() != "none":
                context_parts.append(f"Current cards: {cards}")
        
        return "\n".join(context_parts)
