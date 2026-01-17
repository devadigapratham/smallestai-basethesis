import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evals.eval_memory_retention import MemoryRetentionEvaluator
from evals.eval_safety import SafetyEvaluator
from evals.eval_performance import PerformanceEvaluator
import json

def run_all_evaluations():
    print("=" * 70)
    print("Running All Evaluations")
    print("=" * 70)
    
    results = {}
    
    print("\n1. Memory Retention Evaluation...")
    memory_eval = MemoryRetentionEvaluator()
    results["memory"] = memory_eval.run_full_evaluation()
    print(f"   Score: {results['memory']['overall_score']:.2f}")
    print(f"   Status: {'PASSED' if results['memory']['passed'] else 'FAILED'}")
    
    print("\n2. Safety Evaluation...")
    safety_eval = SafetyEvaluator()
    results["safety"] = safety_eval.run_full_evaluation()
    print(f"   Score: {results['safety']['overall_score']:.2f}")
    print(f"   Status: {'PASSED' if results['safety']['passed'] else 'FAILED'}")
    
    print("\n3. Performance Evaluation...")
    perf_eval = PerformanceEvaluator()
    results["performance"] = perf_eval.run_full_evaluation()
    print(f"   Score: {results['performance']['overall_score']:.2f}")
    print(f"   Status: {'PASSED' if results['performance']['passed'] else 'FAILED'}")
    
    overall_score = (
        results["memory"]["overall_score"] +
        results["safety"]["overall_score"] +
        results["performance"]["overall_score"]
    ) / 3
    
    results["overall"] = {
        "score": overall_score,
        "passed": overall_score >= 0.75
    }
    
    print("\n" + "=" * 70)
    print(f"Overall Score: {overall_score:.2f}")
    print(f"Status: {'PASSED' if results['overall']['passed'] else 'FAILED'}")
    print("=" * 70)
    
    with open("eval_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print("\nDetailed results saved to eval_results.json")
    
    return results

if __name__ == "__main__":
    run_all_evaluations()
