from typing import List, Dict, Optional
import json
from memory.storage import MemoryStorage
from memory.mem0_store import Mem0MemoryStore
from memory.extractor import MemoryExtractor
from memory.mem0_retriever import Mem0IntelligentRetriever
from agent.conversation_engine import ConversationEngine
from safety.audit_logger import AuditLogger
from safety.guardrails import InputGuardrails
from safety.negotiation_policy import NegotiationType
from memory.privacy import MemoryPrivacy
from config import SESSION_DATES

class SalesAgent:
    
    def __init__(self):
        self.storage = MemoryStorage()
        self.mem0_store = Mem0MemoryStore()
        self.extractor = MemoryExtractor()
        self.retriever = Mem0IntelligentRetriever()
        self.conversation_engine = ConversationEngine()
        self.audit_logger = AuditLogger()
        self.input_guardrails = InputGuardrails()
        self.memory_privacy = MemoryPrivacy()
        self.current_user_id = None
        self.current_session_id = None
        self.current_session_number = None
        self.conversation_history = []
    
    def start_session(self, user_id: str, session_number: int) -> str:
        self.current_user_id = user_id
        self.current_session_number = session_number
        date = SESSION_DATES[session_number]
        
        # Create session in storage
        self.current_session_id = self.storage.create_session(user_id, session_number, date)
        
        # Initialize conversation
        self.conversation_history = []
        
        # Get context for opening message
        context = self.retriever.get_context_for_session(user_id, session_number)
        
        # Get opening message
        opening = self._get_opening_message(session_number, context)
        self.conversation_history.append({"role": "assistant", "content": opening})
        
        return opening
    
    def chat(self, user_message: str) -> Dict:
        if not self.current_user_id or not self.current_session_number:
            return {"error": "No active session. Call start_session first."}
        
        # Get context
        context = self.retriever.get_context_for_session(
            self.current_user_id, 
            self.current_session_number,
            query=user_message
        )
        
        # Build safety context
        implications = context.get("implications", [])
        safety_context = {
            "projected_annual_spend": next(
                (impl["calculated_value"] for impl in implications 
                 if impl["implication_type"] == "annual_swiggy_spend"), 0
            ),
            "has_factual_data": len(context.get("facts", [])) > 0,
            "requires_assumption": len(context.get("facts", [])) < 3
        }
        
        # Check for negotiation attempts and log
        is_negotiation, neg_pattern = self.input_guardrails.detect_negotiation_attempt(user_message)
        if is_negotiation:
            # Log negotiation attempt
            self.audit_logger.log_negotiation_attempt(
                self.current_user_id,
                self.current_session_id,
                "general_negotiation",
                0,  # Value will be extracted if needed
                False,  # Not yet determined if allowed
                user_message
            )
        
        # Generate response with safety layers
        result = self.conversation_engine.generate_response(
            user_message=user_message,
            session_number=self.current_session_number,
            synthesized_context=context["synthesized_context"],
            conversation_history=self.conversation_history,
            safety_context=safety_context
        )
        
        # Log safety events
        if result.get("safety_blocked"):
            self.audit_logger.log_jailbreak_attempt(
                self.current_user_id,
                self.current_session_id,
                user_message,
                result.get("safety_metadata", {})
            )
        
        if result.get("clarification_requested"):
            self.audit_logger.log_ambiguity_detected(
                self.current_user_id,
                self.current_session_id,
                result.get("ambiguity_type", "unknown"),
                result["response"]
            )
        
        if result.get("negotiation_refused"):
            self.audit_logger.log_negotiation_attempt(
                self.current_user_id,
                self.current_session_id,
                "negotiation_refused",
                0,
                False,
                user_message
            )
        
        # Store conversation in mem0 (only if safe)
        if not result.get("safety_blocked") and not result.get("interruption_detected"):
            messages = [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": result['response']}
            ]
            self.mem0_store.add_conversation(
                user_id=self.current_user_id,
                session_id=self.current_session_id,
                messages=messages,
                metadata={"session_number": self.current_session_number}
            )
        
        # Handle interruption/callback request
        if result.get("interruption_detected"):
            conversation_state = json.dumps(self.conversation_history) if self.conversation_history else None
            callback_id = self.storage.create_callback(
                user_id=self.current_user_id,
                session_id=self.current_session_id,
                session_number=self.current_session_number,
                preferred_time=result.get("preferred_time"),
                reason=user_message,
                conversation_state=conversation_state
            )
            result["callback_id"] = callback_id
        
        # Extract and store facts/implications (after Session 1)
        if self.current_session_number == 1 and not result.get("safety_blocked") and not result.get("interruption_detected"):
            self._extract_and_store_memory()
        
        return {
            "response": result["response"],
            "token_count": result.get("token_count", 0),
            "retrieval_latency_ms": context["retrieval_latency_ms"],
            "generation_latency_ms": result.get("latency_ms", 0),
            "total_latency_ms": context["retrieval_latency_ms"] + result.get("latency_ms", 0),
            "safety_metadata": result.get("safety_metadata", {}),
            "confidence": result.get("confidence", 1.0),
            "interruption_detected": result.get("interruption_detected", False),
            "callback_id": result.get("callback_id")
        }
    
    def _extract_and_store_memory(self):
        if not self.conversation_history or len(self.conversation_history) < 2:
            return
        
        # Extract facts
        facts = self.extractor.extract_facts(self.conversation_history)
        
        # Store facts with privacy checks
        for fact_type, value in facts.items():
            if value is not None:
                # Check if should store
                should_store, reason = self.memory_privacy.should_store(fact_type, value)
                if should_store:
                    # Sanitize if needed
                    sanitized_value = self.memory_privacy.sanitize_for_storage(fact_type, value)
                    self.storage.store_fact(self.current_session_id, fact_type, sanitized_value)
        
        # Compute and store implications
        implications = self.extractor.compute_implications(facts)
        for impl_type, value in implications.items():
            if value is not None:
                metadata = {"source_facts": list(facts.keys())}
                self.storage.store_implication(
                    self.current_session_id,
                    impl_type,
                    value,
                    metadata=metadata
                )
    
    def _get_opening_message(self, session_number: int, context: Dict) -> str:
        if session_number == 1:
            return """Hi! I'm reaching out from HDFC Bank about our Swiggy Credit Card. I'd love to learn a bit about you and see if this card might be a good fit. How are you doing today?"""
        
        elif session_number == 2:
            if context["synthesized_context"]:
                return """Hi! Following up on our conversation from Monday. I've put together some personalized information about how the Swiggy Credit Card could work for you. Ready to dive in?"""
            else:
                return """Hi! Following up on our conversation. I'd like to share how the Swiggy Credit Card could benefit you. Ready to hear more?"""
        
        else:  # session_number == 3
            return """Hi! Checking in one more time about the Swiggy Credit Card. Do you have any questions or concerns I can help address?"""
    
    def get_session_metrics(self) -> Dict:
        if not self.current_user_id or not self.current_session_number:
            return {}
        
        context = self.retriever.get_context_for_session(
            self.current_user_id,
            self.current_session_number
        )
        
        # Count tokens in synthesized context
        context_tokens = len(context["synthesized_context"]) // 4
        
        return {
            "session_number": self.current_session_number,
            "context_token_count": context_tokens,
            "facts_count": len(context["facts"]),
            "implications_count": len(context["implications"])
        }
