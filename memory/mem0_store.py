from typing import Dict, List, Optional
import time
import json
from config import GROQ_API_KEY, GROQ_BASE_URL, CARD_DETAILS
from memory.privacy import MemoryPrivacy

# Try to import mem0
try:
    from mem0 import Memory
    MEM0_AVAILABLE = True
except ImportError:
    MEM0_AVAILABLE = False
    print("Warning: mem0 not available. Semantic search will be disabled. Install with: pip install mem0ai")

class Mem0MemoryStore:
    def __init__(self):
        if not MEM0_AVAILABLE:
            self.use_fallback = True
            return
        
        self.use_fallback = False
        self.memory = Memory.from_config(
            config={
                "vector_store": {
                    "provider": "chroma",
                    "config": {
                        "collection_name": "conversation_memory",
                        "path": "./chroma_db"
                    }
                },
                "llm": {
                    "provider": "openai",
                    "config": {
                        "model": "gpt-3.5-turbo",
                        "api_key": GROQ_API_KEY,
                        "base_url": GROQ_BASE_URL
                    }
                }
            }
        )
        self.privacy = MemoryPrivacy()
    
    def add_conversation(self, user_id: str, session_id: int, 
                        messages: List[Dict], metadata: Dict = None):
        if self.use_fallback:
            # mem0 not available, skip semantic storage
            return
        
        mem_metadata = {
            "user_id": user_id,
            "session_id": str(session_id),
            **(metadata or {})
        }
        
        self.memory.add(
            messages=messages,
            user_id=user_id,
            session_id=str(session_id),
            metadata=mem_metadata,
            infer=True
        )
    
    def search_memories(self, user_id: str, query: str, 
                      top_k: int = 5, session_id: Optional[int] = None) -> List[Dict]:
        if self.use_fallback:
            # mem0 not available, return empty results (semantic search disabled)
            return []
        
        try:
            results = self.memory.search(
                query=query,
                user_id=user_id,
                limit=top_k,
                filters={"session_id": str(session_id)} if session_id else None
            )
            
            formatted_results = []
            if isinstance(results, dict) and "results" in results:
                for result in results["results"]:
                    formatted_results.append({
                        "text": result.get("memory", ""),
                        "metadata": result.get("metadata", {}),
                        "score": result.get("score", 0.0)
                    })
            elif isinstance(results, list):
                for result in results:
                    formatted_results.append({
                        "text": result.get("memory", "") if isinstance(result, dict) else str(result),
                        "metadata": result.get("metadata", {}) if isinstance(result, dict) else {},
                        "score": result.get("score", 0.0) if isinstance(result, dict) else 0.0
                    })
            
            return formatted_results
        except Exception as e:
            print(f"Error searching memories: {e}")
            return []
    
    def get_all_memories(self, user_id: str, limit: int = 100) -> List[Dict]:
        if self.use_fallback:
            return []
        results = self.memory.get_all(user_id=user_id, limit=limit)
        return results
    
    def delete_memories(self, user_id: str, memory_ids: List[str] = None):
        if self.use_fallback:
            return
        if memory_ids:
            for mem_id in memory_ids:
                self.memory.delete(memory_id=mem_id, user_id=user_id)
        else:
            all_memories = self.get_all_memories(user_id)
            for mem in all_memories:
                if isinstance(mem, dict) and "id" in mem:
                    self.memory.delete(memory_id=mem["id"], user_id=user_id)
