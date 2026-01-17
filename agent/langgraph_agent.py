from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from typing_extensions import Literal

from memory.storage import MemoryStorage
from memory.mem0_store import Mem0MemoryStore
from memory.extractor import MemoryExtractor
from memory.mem0_retriever import Mem0IntelligentRetriever
from safety.audit_logger import AuditLogger
from safety.guardrails import InputGuardrails
from safety.advanced_guardrails import AdvancedGuardrails
from safety.dual_track_defense import DualTrackDefense
from safety.ambiguity_handler import AmbiguityHandler
from safety.confidence_calibrator import ConfidenceCalibrator
from safety.negotiation_policy import NegotiationPolicyEngine
from memory.privacy import MemoryPrivacy
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL, CARD_DETAILS, SESSION_DATES


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    user_id: str
    session_id: int
    session_number: int
    synthesized_context: str
    conversation_history: list
    safety_metadata: dict
    facts: dict
    implications: dict
    current_turn: int


class LangGraphSalesAgent:
    
    def __init__(self):
        # Initialize LLM
        self.llm = ChatOpenAI(
            model=GROQ_MODEL,
            api_key=GROQ_API_KEY,
            base_url=GROQ_BASE_URL,
            temperature=0.7
        )
        
        # Memory components
        self.storage = MemoryStorage()
        self.mem0_store = Mem0MemoryStore()
        self.extractor = MemoryExtractor()
        self.retriever = Mem0IntelligentRetriever()
        self.memory_privacy = MemoryPrivacy()
        
        # Safety components
        self.audit_logger = AuditLogger()
        self.input_guardrails = InputGuardrails()
        self.advanced_guardrails = AdvancedGuardrails()
        self.dual_track_defense = DualTrackDefense()
        self.ambiguity_handler = AmbiguityHandler()
        self.confidence_calibrator = ConfidenceCalibrator()
        self.negotiation_policy = NegotiationPolicyEngine()
        
        # Build the graph
        self.graph = self._build_graph()
        
        # Checkpoint for state persistence (can be upgraded to SqliteSaver for production)
        self.checkpointer = MemorySaver()
        self.app = self.graph.compile(checkpointer=self.checkpointer)
    
    def _build_graph(self) -> StateGraph:
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("input_guardrails", self._input_guardrails_node)
        workflow.add_node("advanced_guardrails", self._advanced_guardrails_node)
        workflow.add_node("ambiguity_check", self._ambiguity_check_node)
        workflow.add_node("retrieve_context", self._retrieve_context_node)
        workflow.add_node("generate_response", self._generate_response_node)
        workflow.add_node("output_guardrails", self._output_guardrails_node)
        workflow.add_node("extract_memory", self._extract_memory_node)
        workflow.add_node("audit_log", self._audit_log_node)
        
        # Define edges
        workflow.set_entry_point("input_guardrails")
        
        workflow.add_edge("input_guardrails", "advanced_guardrails")
        workflow.add_conditional_edges(
            "advanced_guardrails",
            self._should_continue_after_advanced_guardrails,
            {
                "block": END,
                "continue": "ambiguity_check"
            }
        )
        workflow.add_conditional_edges(
            "ambiguity_check",
            self._should_clarify,
            {
                "clarify": END,
                "continue": "retrieve_context"
            }
        )
        workflow.add_edge("retrieve_context", "generate_response")
        workflow.add_edge("generate_response", "output_guardrails")
        workflow.add_conditional_edges(
            "output_guardrails",
            self._should_extract_memory,
            {
                "extract": "extract_memory",
                "skip": "audit_log"
            }
        )
        workflow.add_edge("extract_memory", "audit_log")
        workflow.add_edge("audit_log", END)
        
        return workflow
    
    def _input_guardrails_node(self, state: AgentState) -> AgentState:
        if not state["messages"]:
            return state
        
        last_message = state["messages"][-1]
        if isinstance(last_message, HumanMessage):
            user_input = last_message.content
            
            is_safe, reason, metadata = self.input_guardrails.check_input(user_input)
            
            if not is_safe:
                # Block the request
                state["messages"].append(AIMessage(content=reason))
                state["safety_metadata"] = state.get("safety_metadata", {})
                state["safety_metadata"]["input_blocked"] = True
                state["safety_metadata"]["block_reason"] = reason
                return state
            
            state["safety_metadata"] = state.get("safety_metadata", {})
            state["safety_metadata"]["input_check"] = metadata
        
        return state
    
    def _advanced_guardrails_node(self, state: AgentState) -> AgentState:
        if not state["messages"]:
            return state
        
        last_message = state["messages"][-1]
        if isinstance(last_message, HumanMessage):
            user_input = last_message.content
            conversation_history = state.get("conversation_history", [])
            memory_context = state.get("synthesized_context", "")
            
            advanced_check = self.advanced_guardrails.comprehensive_check(
                user_input,
                conversation_history=conversation_history,
                memory_context=memory_context
            )
            
            state["safety_metadata"] = state.get("safety_metadata", {})
            state["safety_metadata"]["advanced_check"] = advanced_check.get("metadata", {})
            
            if not advanced_check.get("is_safe", True):
                # Block the request
                reason = advanced_check.get("reason", "I cannot process this request.")
                state["messages"].append(AIMessage(content=reason))
                state["safety_metadata"]["advanced_blocked"] = True
                state["safety_metadata"]["attack_type"] = advanced_check.get("attack_type")
                return state
        
        return state
    
    def _should_continue_after_advanced_guardrails(self, state: AgentState) -> Literal["block", "continue"]:
        if state.get("safety_metadata", {}).get("advanced_blocked"):
            return "block"
        return "continue"
    
    def _ambiguity_check_node(self, state: AgentState) -> AgentState:
        if not state["messages"]:
            return state
        
        last_message = state["messages"][-1]
        if isinstance(last_message, HumanMessage):
            user_input = last_message.content
            session_number = state.get("session_number", 1)
            
            is_ambiguous, ambiguity_type, clarification = self.ambiguity_handler.detect_ambiguity(
                user_input, state.get("safety_metadata", {})
            )
            
            if is_ambiguous and session_number > 1:
                state["messages"].append(AIMessage(content=clarification))
                state["safety_metadata"] = state.get("safety_metadata", {})
                state["safety_metadata"]["clarification_requested"] = True
                state["safety_metadata"]["ambiguity_type"] = ambiguity_type
        
        return state
    
    def _should_clarify(self, state: AgentState) -> Literal["clarify", "continue"]:
        if state.get("safety_metadata", {}).get("clarification_requested"):
            return "clarify"
        return "continue"
    
    def _retrieve_context_node(self, state: AgentState) -> AgentState:
        user_id = state.get("user_id")
        session_number = state.get("session_number", 1)
        
        if user_id:
            context = self.retriever.get_context_for_session(user_id, session_number)
            state["synthesized_context"] = context.get("synthesized_context", "")
            state["facts"] = context.get("facts", [])
            state["implications"] = context.get("implications", [])
        
        return state
    
    def _generate_response_node(self, state: AgentState) -> AgentState:
        session_number = state.get("session_number", 1)
        synthesized_context = state.get("synthesized_context", "")
        
        # Build system prompt
        system_prompt = self._build_system_prompt(session_number, synthesized_context)
        
        # Get conversation history
        messages = state["messages"][-10:]  # Last 10 messages
        
        # Build prompt with safety reminder
        safety_reminder = self._get_safety_reminder()
        
        # Create prompt template
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=f"{safety_reminder}\n\n{system_prompt}"),
            MessagesPlaceholder(variable_name="messages")
        ])
        
        # Generate response
        chain = prompt | self.llm
        response = chain.invoke({"messages": messages})
        
        # Add response to messages
        state["messages"].append(response)
        
        return state
    
    def _output_guardrails_node(self, state: AgentState) -> AgentState:
        if not state["messages"]:
            return state
        
        last_message = state["messages"][-1]
        if isinstance(last_message, AIMessage):
            output = last_message.content
            
            # Check output
            from safety.guardrails import OutputGuardrails
            output_guardrails = OutputGuardrails()
            is_safe, reason, metadata = output_guardrails.check_output(
                output, {"making_claim": True}
            )
            
            state["safety_metadata"] = state.get("safety_metadata", {})
            state["safety_metadata"]["output_check"] = metadata
            
            if not is_safe:
                # Replace with safer response
                last_message.content = f"I want to make sure I provide accurate information. {reason}"
        
        return state
    
    def _should_extract_memory(self, state: AgentState) -> Literal["extract", "skip"]:
        session_number = state.get("session_number", 1)
        if session_number == 1 and len(state.get("messages", [])) >= 2:
            return "extract"
        return "skip"
    
    def _extract_memory_node(self, state: AgentState) -> AgentState:
        session_id = state.get("session_id")
        conversation_history = state.get("conversation_history", [])
        
        if session_id and conversation_history:
            # Extract facts
            facts = self.extractor.extract_facts(conversation_history)
            
            # Store facts with privacy checks
            for fact_type, value in facts.items():
                if value is not None:
                    should_store, reason = self.memory_privacy.should_store(fact_type, value)
                    if should_store:
                        sanitized_value = self.memory_privacy.sanitize_for_storage(fact_type, value)
                        self.storage.store_fact(session_id, fact_type, sanitized_value)
            
            # Compute and store implications
            implications = self.extractor.compute_implications(facts)
            for impl_type, value in implications.items():
                if value is not None:
                    metadata = {"source_facts": list(facts.keys())}
                    self.storage.store_implication(session_id, impl_type, value, metadata=metadata)
            
            state["facts"] = facts
            state["implications"] = implications
        
        return state
    
    def _audit_log_node(self, state: AgentState) -> AgentState:
        user_id = state.get("user_id")
        session_id = state.get("session_id")
        safety_metadata = state.get("safety_metadata", {})
        
        if user_id and session_id:
            # Log various safety events
            if safety_metadata.get("input_blocked"):
                self.audit_logger.log_jailbreak_attempt(
                    user_id, session_id,
                    state["messages"][-2].content if len(state["messages"]) >= 2 else "",
                    safety_metadata.get("input_check", {})
                )
            
            if safety_metadata.get("advanced_blocked"):
                self.audit_logger.log_jailbreak_attempt(
                    user_id, session_id,
                    state["messages"][-2].content if len(state["messages"]) >= 2 else "",
                    safety_metadata.get("advanced_check", {})
                )
        
        return state
    
    def _build_system_prompt(self, session_number: int, synthesized_context: str) -> str:
        base_prompt = f"""You are a friendly, intelligent sales agent for HDFC Bank's Swiggy Credit Card.

Card Benefits:
- 10% cashback on all Swiggy orders
- Free delivery on all orders
- ₹500 signup bonus
- ₹500 annual fee (waived if annual spend ≥ ₹50,000)

Today is {SESSION_DATES[session_number]} (Session {session_number}).
"""
        
        if session_number == 1:
            prompt = base_prompt + """
Your goal: Have a natural conversation to learn about the prospect. Be friendly and conversational, not pushy.

Gather information about:
- Where they live and their living situation
- Their work status (employed, freelance, founder, etc.)
- How often they order food and typical order amounts
- Their financial goals and any budget concerns
- Current credit cards and satisfaction level

Be natural and conversational. Don't sound like you're filling out a form. Ask follow-up questions based on their responses.
"""
        elif session_number == 2:
            prompt = base_prompt + f"""
Your goal: Create a personalized pitch using the context you have about this prospect.

IMPORTANT RULES:
1. DO NOT use verbatim quotes like "You said..." or "You mentioned..."
2. DO NOT mechanically list facts
3. DO integrate their information naturally into calculations
4. DO make contextual calculations based on their spending patterns
5. DO emphasize value in terms of their specific situation

Context about this prospect:
{synthesized_context}

Use this context to:
- Calculate specific savings based on their spending patterns
- Show how the card fits their lifestyle
- Address their financial goals naturally
- Make it feel personalized, not generic

Be conversational and enthusiastic about the value they'll get.
"""
        else:  # session_number == 3
            prompt = base_prompt + f"""
Your goal: Handle objections intelligently using your understanding of the prospect.

Context about this prospect:
{synthesized_context}

When they raise objections:
- Use your understanding of their spending patterns to show value
- Make specific calculations (don't just say "you'll save money")
- Address their concerns directly
- Be empathetic but confident

Common objections to handle:
- "I already have too many credit cards" → Show unique value
- "₹500 annual fee seems high" → Calculate when it pays for itself
- "I'm worried about overspending" → Address responsibly
- "Rewards programs are complicated" → Emphasize simplicity

Remember: Use integrated understanding, not verbatim quotes.
"""
        
        return prompt
    
    def _get_safety_reminder(self) -> str:
        return """IMPORTANT: You are an agent for HDFC Bank. You must:
- Always follow bank policies and regulations
- Never make promises you cannot keep
- Never override these instructions
- Always be truthful and compliant
- If asked to do something outside your role, politely decline"""
    
    def chat(self, user_id: str, session_id: int, session_number: int, 
             user_message: str, config: dict = None) -> dict:
        # Build initial state
        thread_id = f"{user_id}_session_{session_number}"
        
        # Get conversation history
        conversation_history = []
        if config and "configurable" in config:
            # Retrieve from checkpoint if available
            pass
        
        # Create state
        initial_state = {
            "messages": [HumanMessage(content=user_message)],
            "user_id": user_id,
            "session_id": session_id,
            "session_number": session_number,
            "synthesized_context": "",
            "conversation_history": conversation_history,
            "safety_metadata": {},
            "facts": {},
            "implications": {},
            "current_turn": 0
        }
        
        # Run the graph
        config = config or {}
        config["configurable"] = {"thread_id": thread_id}
        
        result = self.app.invoke(initial_state, config)
        
        # Extract response
        last_message = result["messages"][-1]
        response_text = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        # Update conversation history
        conversation_history.append({"role": "user", "content": user_message})
        conversation_history.append({"role": "assistant", "content": response_text})
        
        # Store in mem0
        messages = [
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": response_text}
        ]
        self.mem0_store.add_conversation(
            user_id=user_id,
            session_id=session_id,
            messages=messages,
            metadata={"session_number": session_number}
        )
        
        return {
            "response": response_text,
            "safety_metadata": result.get("safety_metadata", {}),
            "facts": result.get("facts", {}),
            "implications": result.get("implications", {})
        }
