import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
from config import CHROMA_DB_PATH
import uuid

class SemanticStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=CHROMA_DB_PATH,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="conversation_memory",
            metadata={"hnsw:space": "cosine"}
        )
    
    def store_conversation(self, user_id: str, session_id: int, 
                          conversation_text: str, metadata: Dict = None):
        doc_id = f"{user_id}_session_{session_id}_{uuid.uuid4().hex[:8]}"
        
        store_metadata = {
            "user_id": user_id,
            "session_id": session_id,
            **(metadata or {})
        }
        
        self.collection.add(
            ids=[doc_id],
            documents=[conversation_text],
            metadatas=[store_metadata]
        )
        return doc_id
    
    def search_relevant_context(self, user_id: str, query: str, 
                               top_k: int = 5, session_filter: Optional[int] = None) -> List[Dict]:
        where_clause = {"user_id": user_id}
        if session_filter:
            where_clause["session_id"] = session_filter
        
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_clause if where_clause else None
        )
        
        contexts = []
        if results['documents'] and len(results['documents'][0]) > 0:
            for i, doc in enumerate(results['documents'][0]):
                contexts.append({
                    "text": doc,
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                    "distance": results['distances'][0][i] if results['distances'] else None
                })
        
        return contexts
    
    def get_all_user_conversations(self, user_id: str) -> List[Dict]:
        results = self.collection.get(
            where={"user_id": user_id}
        )
        
        conversations = []
        if results['documents']:
            for i, doc in enumerate(results['documents']):
                conversations.append({
                    "text": doc,
                    "metadata": results['metadatas'][i] if results['metadatas'] else {},
                    "id": results['ids'][i]
                })
        
        return conversations
