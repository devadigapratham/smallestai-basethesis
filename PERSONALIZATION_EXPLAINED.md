# Multi-User Personalization Explained

## How the System Personalizes for Each User

The system is **fully multi-user** - each user gets their own isolated memory and personalized responses.

### Key Architecture Points

1. **User Isolation via `user_id`**
   - Every function takes `user_id` as a parameter
   - All storage operations filter by `user_id`
   - Memory is completely isolated between users

2. **Storage Structure**
   ```python
   # SQLite Tables
   sessions: (id, user_id, session_number, date)
   facts: (id, session_id, fact_type, value)  # session_id links to user_id
   implications: (id, session_id, implication_type, calculated_value)
   
   # mem0 (Semantic Store)
   Memories stored with metadata: {"user_id": "raj_001", "session_id": 1}
   ```

3. **Retrieval Process**
   ```python
   # When user "raj_001" starts Session 2:
   context = retriever.get_context_for_session("raj_001", 2)
   
   # This:
   # 1. Gets all sessions for "raj_001" only
   # 2. Gets facts for "raj_001" only  
   # 3. Gets implications for "raj_001" only
   # 4. Searches mem0 memories for "raj_001" only
   # 5. Synthesizes context from "raj_001"'s data only
   ```

### Example: Three Different Users

#### User 1: Raj (High Spender, Bangalore)
```python
user_id = "raj_bangalore_001"

Session 1:
- Location: "Koramangala, Bangalore"
- Work: "Software engineer"
- Spending: "₹12,000-15,000/month on Swiggy"

Session 2 Context Retrieved:
- Annual spend: ₹144,000-180,000
- Annual cashback: ₹14,400-18,000
- Fee waiver: YES (exceeds ₹50k)
- Net savings: ₹14,400-18,000 (fee waived)

Session 2 Response:
"Based on your spending of around ₹12,000-15,000 per month on Swiggy, 
you'd earn ₹14,400-18,000 in cashback annually. Since you're spending 
well over ₹50,000 per year, the ₹500 annual fee gets automatically waived, 
so you'd save the full amount!"
```

#### User 2: Priya (Moderate Spender, Nashik)
```python
user_id = "priya_nashik_002"

Session 1:
- Location: "Nashik, Maharashtra"
- Work: "Teacher"
- Spending: "₹2,400-3,600/month on Swiggy"

Session 2 Context Retrieved:
- Annual spend: ₹28,800-43,200
- Annual cashback: ₹2,880-4,320
- Fee waiver: NO (below ₹50k)
- Net savings: ₹2,380-3,820 (after ₹500 fee)

Session 2 Response:
"With your spending of around ₹2,400-3,600 per month, you'd earn 
₹2,880-4,320 in cashback each year. After the ₹500 annual fee, that's 
₹2,380-3,820 in net savings. The card pays for itself after about 
5-6 months of your typical spending!"
```

#### User 3: Arjun (Student, Mumbai)
```python
user_id = "arjun_mumbai_003"

Session 1:
- Location: "Mumbai (Student)"
- Work: "Student"
- Spending: "₹600-800/month on Swiggy"

Session 2 Context Retrieved:
- Annual spend: ₹7,200-9,600
- Annual cashback: ₹720-960
- Fee waiver: NO (below ₹50k)
- Net savings: ₹220-460 (after ₹500 fee)

Session 2 Response:
"As a student, this could be a great first credit card to build your 
credit history. With your spending of ₹600-800 per month, you'd earn 
₹720-960 in cashback annually. After the ₹500 fee, that's ₹220-460 
in savings, plus you get the ₹500 signup bonus which helps offset the 
first year's fee!"
```

### How Personalization Happens

1. **Location-Based Adaptation**
   - Stored exactly as provided: "Koramangala" vs "Nashik" vs "Mumbai"
   - LLM uses its knowledge + context to adapt:
     - Bangalore (Koramangala) → Tech hub, higher spending power
     - Nashik → Smaller city, more budget-conscious
     - Mumbai (Student) → Hostel life, first credit card

2. **Spending-Based Calculations**
   - Each user's spending pattern → unique calculations
   - High spender → Focus on fee waiver, maximum savings
   - Moderate spender → Break-even analysis, value proposition
   - Low spender → First card benefits, signup bonus emphasis

3. **Lifestyle Inference**
   - Location + Work + Spending → Lifestyle pattern
   - Software engineer in Bangalore → Busy professional, convenience-focused
   - Teacher in Nashik → Budget-conscious, value-focused
   - Student in Mumbai → Building credit, first-time user

4. **Context Synthesis**
   - NOT verbatim quotes: "You said you spend ₹12,000/month"
   - Natural integration: "With your spending patterns..."
   - Contextual calculations: "Based on your ₹12k/month..."

### Code Flow for Multi-User

```python
# User 1 starts Session 2
agent1 = SalesAgent()
agent1.start_session("raj_001", 2)
# → Retrieves ONLY "raj_001"'s data
# → Synthesizes context from "raj_001"'s facts/implications
# → Generates personalized response

# User 2 starts Session 2 (simultaneously, different agent instance)
agent2 = SalesAgent()
agent2.start_session("priya_002", 2)
# → Retrieves ONLY "priya_002"'s data
# → Synthesizes context from "priya_002"'s facts/implications
# → Generates different personalized response

# No data mixing! Each user's memory is isolated.
```

### Database Queries (User-Specific)

```python
# SQLite queries filter by user_id
def get_facts(self, user_id: str):
    query = session.query(Fact, Session)
        .join(Session, Fact.session_id == Session.id)
        .filter(Session.user_id == user_id)  # ← User isolation
    return results

# mem0 searches filter by user_id
def search_memories(self, user_id: str, query: str):
    results = self.memory.search(
        query=query,
        user_id=user_id,  # ← User isolation
        limit=top_k
    )
    return results
```

### Scalability

- **Concurrent Users**: Each agent instance handles one user
- **Database**: SQLite handles multiple users (indexed by user_id)
- **mem0**: Vector store handles multiple users (metadata filtering)
- **No Cross-Contamination**: Impossible for User A to see User B's data

### Summary

✅ **Multi-User**: Each user has unique `user_id`  
✅ **Isolated Memory**: Storage filtered by `user_id`  
✅ **Personalized Context**: Retrieval is user-specific  
✅ **Adaptive Responses**: LLM uses user's context  
✅ **Scalable**: Handles unlimited concurrent users  
✅ **Secure**: No data leakage between users  

The system is **production-ready for multi-user scenarios** - it's not limited to one person!
