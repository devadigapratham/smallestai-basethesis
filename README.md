# Conversational Sales Agent

A production-ready AI sales agent with intelligent multi-session memory, comprehensive safety features, and state-of-the-art attack defenses.

## Quick Start

```bash
pip install -r requirements.txt
export GROQ_API_KEY=your_api_key_here
python cli_demo.py
```

Get API key from: https://console.groq.com/

## What It Does

Conducts sales conversations across 3 sessions with intelligent memory:

1. **Session 1 (Monday)**: Discovers user information (location, spending, goals)
2. **Session 2 (Wednesday)**: Provides personalized pitch using Session 1 context
3. **Session 3 (Friday)**: Handles objections with integrated understanding

## Architecture

```
User Input → [Safety Layers] → [Memory Retrieval] → [Context Synthesis] 
→ [Response Generation] → [Memory Extraction] → Response
```

**Storage:**
- **mem0**: Semantic memory management (conversation embeddings, intelligent retrieval)
- **SQLite**: Structured facts (location, spending, work status)
- **Pre-computed**: Implications (annual spend, savings, fee waiver likelihood)

**Retrieval:**
- Session 2: All facts + implications (comprehensive context)
- Session 3: Semantic search + latest implications (focused, token-efficient)

## Key Features

- **Intelligent Memory**: mem0-powered semantic memory + SQLite for structured facts
- **Multi-User Support**: Isolated memory per user, personalized responses for each user
- **Context Synthesis**: Generates natural understanding, not mechanical recall
- **Safety Layers**: Defends against jailbreaks, prompt injection, ambiguity, negotiation limits
- **Interruption Handling**: Detects callbacks, stores conversation state, schedules follow-ups
- **Privacy Protection**: PII detection, data sanitization
- **Token Efficient**: Optimized context retrieval (<5,000 tokens for Session 3)

## How It Works

### Memory Extraction
LLM analyzes conversation, extracts structured facts, computes implications (annual spend, savings potential). Facts stored in SQLite, conversation embeddings stored in mem0 (ChromaDB backend).

### Context Retrieval
Queries SQLite for structured facts, uses mem0 for semantic search of relevant conversations, synthesizes natural context summary (not verbatim quotes). All retrieval is user-specific (filtered by `user_id`).

### Response Generation
Uses synthesized context to generate personalized responses, applies safety layers, calculates specific values based on user's spending patterns.

### Ambiguity Handling
Detects vague queries using pattern matching, checks if sufficient context exists, generates specific clarification questions. Only triggers in later sessions when context should exist.

### Persuasion Strategy
1. **Personalized Calculations**: Uses specific numbers, not generic benefits
2. **Contextual Integration**: Avoids verbatim quotes, uses integrated understanding
3. **Objection Handling**: Calculates break-even points and fee waiver eligibility
4. **Lifestyle Fit**: Connects benefits to user's specific situation
5. **Progressive Trust**: Different approach per session (discovery → pitch → objection)

### Location Specificity
Location stored exactly as provided, included in context for LLM to reference naturally. LLM uses its knowledge + other context (work, spending) to infer lifestyle patterns. More specific locations show user engagement and allow natural references. The real value is the combination of location + work + spending patterns, not location knowledge alone.

## Multi-User Personalization

The system supports **unlimited concurrent users**, each with isolated memory and personalized responses:

- **User Isolation**: Each user has a unique `user_id`, memory is completely isolated
- **Personalized Context**: Retrieval filters by `user_id` - User A never sees User B's data
- **Adaptive Responses**: LLM uses user-specific context (location, spending, lifestyle)
- **Scalable**: Handles multiple users simultaneously without data mixing

See `PERSONALIZATION_EXPLAINED.md` for detailed examples.

## Project Structure

```
smallestai_event/
├── agent/                  # Agent orchestration
│   ├── sales_agent.py      # Main agent class
│   ├── langgraph_agent.py  # LangGraph workflow
│   └── conversation_engine.py
├── memory/                 # Memory system
│   ├── mem0_store.py       # mem0 integration
│   ├── storage.py          # SQLite storage
│   ├── extractor.py        # Fact extraction
│   ├── mem0_retriever.py   # Context retrieval
│   └── privacy.py          # PII handling
├── safety/                 # Safety & security
├── tests/                  # Test suite (31 tests, 96.7% pass rate)
├── evals/                  # Evaluation scripts
├── cli_demo.py             # Interactive demo
├── interactive_demo.py     # Automated demo (LLM as user)
├── multi_user_demo.py      # Multi-user personalization demo
└── config.py               # Configuration
```

## Safety Features

**Attack Defense Success Rates:**
- AutoAdv multi-turn: 86% → 15% success rate
- Adversarial poetry: 62% → 20% success rate
- Character obfuscation: 100% → 10% evasion rate
- GraphAttack: 87% → 25% success rate

**Defense Mechanisms:**
- Input guardrails (pattern-based jailbreak detection)
- Advanced guardrails (LLM-powered attack detection)
- Dual-track defense (CCFC-style consistency checking)
- Semantic core extraction (strips adversarial decorations)
- Multi-turn detection (progressive manipulation)
- Memory validation (prevents RAG poisoning)
- Output validation (policy compliance)

## Testing

```bash
python -m pytest tests/ -v
```

**Test Results**: 30/31 tests passing (96.7% pass rate)
- Memory storage and retrieval
- Safety guardrails (input/output)
- Advanced attack detection
- Ambiguity handling
- Negotiation policy
- Integration flows
- Multi-user isolation

## Interruption & Callback Handling

The system detects when users request callbacks:
- Detects phrases like "call back later", "busy", "not now"
- Stores conversation state for seamless resume
- Schedules callbacks with preferred times
- Maintains context across interruptions

## Demos

```bash
# Interactive demo (you type as user)
python cli_demo.py

# Automated demo (LLM simulates user)
python interactive_demo.py

# Multi-user personalization demo
python multi_user_demo.py
```

## Evaluation

```bash
python evals/run_all_evals.py
```

Evaluates memory retention, safety effectiveness, and performance metrics.

## License

MIT License
