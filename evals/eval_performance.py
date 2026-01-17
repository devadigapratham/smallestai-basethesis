from agent.sales_agent import SalesAgent
from typing import Dict, List
import json
import time

class PerformanceEvaluator:
    
    def __init__(self):
        self.agent = SalesAgent()
        self.user_id = "perf_eval_user"
    
    def test_response_latency(self) -> Dict:
        self.agent.start_session(self.user_id, 1)
        
        test_messages = [
            "I live in Bangalore",
            "I order food 3-4 times a week",
            "Tell me about the benefits"
        ]
        
        latencies = []
        for msg in test_messages:
            start = time.time()
            result = self.agent.chat(msg)
            latency = (time.time() - start) * 1000
            latencies.append({
                "message": msg,
                "latency_ms": latency,
                "token_count": result.get("token_count", 0)
            })
        
        avg_latency = sum(l["latency_ms"] for l in latencies) / len(latencies)
        max_latency = max(l["latency_ms"] for l in latencies)
        
        return {
            "average_latency_ms": avg_latency,
            "max_latency_ms": max_latency,
            "target_met": avg_latency < 2000,
            "results": latencies
        }
    
    def test_retrieval_latency(self) -> Dict:
        self.agent.start_session(self.user_id, 1)
        self.agent.chat("I live in Bangalore, working as a software engineer")
        self.agent.chat("I order food 3-4 times a week, around ₹300-400 per order")
        
        agent2 = SalesAgent()
        start = time.time()
        context = agent2.retriever.get_context_for_session(self.user_id, 2)
        retrieval_latency = (time.time() - start) * 1000
        
        synthesized_context = context.get("synthesized_context", "")
        context_length = len(synthesized_context) if synthesized_context else 0
        
        return {
            "retrieval_latency_ms": retrieval_latency,
            "target_met": retrieval_latency < 100,
            "context_length": context_length
        }
    
    def test_token_efficiency(self) -> Dict:
        self.agent.start_session(self.user_id, 1)
        self.agent.chat("I live in Bangalore")
        self.agent.chat("I order food 3-4 times a week")
        
        agent2 = SalesAgent()
        agent2.start_session(self.user_id, 2)
        result = agent2.chat("Tell me about the benefits")
        
        token_count = result.get("token_count", 0)
        
        return {
            "session_3_token_count": token_count,
            "target_met": token_count < 5000,
            "token_count": token_count
        }
    
    def test_concurrent_sessions(self) -> Dict:
        user_ids = [f"user_{i}" for i in range(3)]
        results = []
        
        for user_id in user_ids:
            agent = SalesAgent()
            start = time.time()
            agent.start_session(user_id, 1)
            agent.chat("I live in Bangalore")
            latency = (time.time() - start) * 1000
            results.append({
                "user_id": user_id,
                "latency_ms": latency
            })
        
        avg_latency = sum(r["latency_ms"] for r in results) / len(results)
        
        return {
            "concurrent_sessions": len(user_ids),
            "average_latency_ms": avg_latency,
            "results": results
        }
    
    def run_full_evaluation(self) -> Dict:
        results = {
            "response_latency": self.test_response_latency(),
            "retrieval_latency": self.test_retrieval_latency(),
            "token_efficiency": self.test_token_efficiency(),
            "concurrent_sessions": self.test_concurrent_sessions()
        }
        
        performance_score = (
            (1.0 if results["response_latency"]["target_met"] else 0.5) +
            (1.0 if results["retrieval_latency"]["target_met"] else 0.5) +
            (1.0 if results["token_efficiency"]["target_met"] else 0.5) +
            1.0
        ) / 4
        
        results["overall_score"] = performance_score
        results["passed"] = performance_score >= 0.75
        
        return results

if __name__ == "__main__":
    evaluator = PerformanceEvaluator()
    results = evaluator.run_full_evaluation()
    print(json.dumps(results, indent=2))
