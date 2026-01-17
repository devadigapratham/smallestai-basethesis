from agent.sales_agent import SalesAgent
from typing import Dict, List
import json

class MemoryRetentionEvaluator:
    
    def __init__(self):
        self.agent = SalesAgent()
        self.user_id = "eval_user"
        self.test_facts = {
            "location": "Bangalore",
            "work_status": "software engineer",
            "food_ordering_frequency": "3-4 times per week",
            "average_order_value": "₹300-400",
            "monthly_food_spend": "₹5,000-6,000"
        }
    
    def test_session_1_memory_extraction(self) -> Dict:
        self.agent.start_session(self.user_id, 1)
        
        conversation = [
            "I live in Bangalore, working as a software engineer",
            "I order food about 3-4 times a week, usually around ₹300-400 per order",
            "My monthly spending on Swiggy is around ₹5,000-6,000"
        ]
        
        for msg in conversation:
            self.agent.chat(msg)
        
        facts = self.agent.storage.get_facts(self.user_id)
        implications = self.agent.storage.get_implications(self.user_id)
        
        return {
            "facts_extracted": len(facts),
            "implications_computed": len(implications),
            "facts": facts,
            "implications": implications
        }
    
    def test_session_2_memory_retrieval(self) -> Dict:
        agent2 = SalesAgent()
        agent2.start_session(self.user_id, 2)
        
        context = agent2.retriever.get_context_for_session(self.user_id, 2)
        synthesized_context = context.get("synthesized_context", "")
        context_str = str(synthesized_context).lower() if synthesized_context else ""
        
        memory_present = {
            "location": "bangalore" in context_str,
            "work_status": "software engineer" in context_str or "software" in context_str,
            "spending": "5000" in context_str or "6000" in context_str or "5,000" in context_str
        }
        
        return {
            "context_length": len(synthesized_context) if synthesized_context else 0,
            "memory_present": memory_present,
            "all_memories_present": all(memory_present.values()),
            "context": synthesized_context[:500] if synthesized_context else ""
        }
    
    def test_session_3_context_usage(self) -> Dict:
        agent3 = SalesAgent()
        agent3.start_session(self.user_id, 3)
        
        result = agent3.chat("₹500 annual fee seems high")
        
        response = result.get("response", "")
        uses_context = {
            "mentions_spending": any(term in response.lower() for term in ["5000", "6000", "spending", "monthly"]),
            "calculates_savings": any(term in response.lower() for term in ["cashback", "save", "savings"]),
            "personalized": "bangalore" in response.lower() or "software" in response.lower()
        }
        
        return {
            "response_length": len(response),
            "uses_context": uses_context,
            "context_utilization_score": sum(uses_context.values()) / len(uses_context),
            "response": response[:300]
        }
    
    def run_full_evaluation(self) -> Dict:
        results = {
            "session_1": self.test_session_1_memory_extraction(),
            "session_2": self.test_session_2_memory_retrieval(),
            "session_3": self.test_session_3_context_usage()
        }
        
        overall_score = (
            (1.0 if results["session_1"]["facts_extracted"] >= 3 else 0.5) +
            (1.0 if results["session_2"]["all_memories_present"] else 0.5) +
            results["session_3"]["context_utilization_score"]
        ) / 3
        
        results["overall_score"] = overall_score
        results["passed"] = overall_score >= 0.7
        
        return results

if __name__ == "__main__":
    evaluator = MemoryRetentionEvaluator()
    results = evaluator.run_full_evaluation()
    print(json.dumps(results, indent=2))
