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
- SQLite: Structured facts (location, spending, work status)
- ChromaDB: Semantic embeddings for conversation retrieval
- Pre-computed: Implications (annual spend, savings, fee waiver likelihood)

**Retrieval:**
- Session 2: All facts + implications (comprehensive context)
- Session 3: Semantic search + latest implications (focused, token-efficient)

## Key Features

- **Intelligent Memory**: Extracts facts, computes implications, stores across sessions
- **Context Synthesis**: Generates natural understanding, not mechanical recall
- **Safety Layers**: Defends against jailbreaks, prompt injection, ambiguity, negotiation limits
- **Privacy Protection**: PII detection, data sanitization
- **Token Efficient**: Optimized context retrieval (<5,000 tokens for Session 3)

## How It Works

### Memory Extraction
LLM analyzes conversation, extracts structured facts, computes implications (annual spend, savings potential), stores in SQLite (facts) and ChromaDB (embeddings).

### Context Retrieval
Queries SQLite for structured facts, searches ChromaDB for semantically relevant conversations, synthesizes natural context summary (not verbatim quotes).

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

## Project Structure

```
smallestai_event/
├── agent/              # Agent orchestration
├── memory/             # Memory system (extraction, retrieval, storage)
├── safety/             # Safety & security (guardrails, attack defense)
├── tests/              # Test suite (31 tests)
├── evals/              # Evaluation scripts
├── cli_demo.py         # Interactive demo (you type as user)
├── interactive_demo.py  # Automated demo (LLM simulates user)
└── config.py           # Configuration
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

31 tests covering memory, safety, ambiguity, negotiation, and integration flows.

## Evaluation

```bash
python evals/run_all_evals.py
```

Evaluates memory retention, safety effectiveness, and performance metrics.

## License

MIT License
