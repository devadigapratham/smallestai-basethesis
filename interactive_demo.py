import os

from agent.sales_agent import SalesAgent
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import time

console = Console()

# User simulation LLM
user_llm = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
user_model = "llama-3.1-8b-instant"

def print_header(text, style="bold cyan"):
    console.print(f"\n{'='*70}", style=style)
    console.print(f"  {text}", style=style)
    console.print(f"{'='*70}\n", style=style)

def print_agent(message):
    console.print(Panel(message, title="[bold green]Agent[/bold green]", border_style="green"))

def print_user(message):
    console.print(Panel(message, title="[bold blue]User[/bold blue]", border_style="blue"))

def generate_user_response(agent_message, conversation_history, session_number, turn_number=0):
    """Generate a realistic user response using LLM"""
    
    # Provide specific information in Session 1 to trigger memory extraction
    session1_info = {
        0: "Respond positively: 'I'm doing well, thanks! I'm interested in learning more about the card.'",
        1: "Provide location AND work: 'I live in Koramangala, Bangalore, and I work as a software engineer.' (Must include both city and job)",
        2: "Provide ordering frequency: 'I order food about 3-4 times per week from Swiggy.' (Must include specific frequency)",
        3: "Provide order value: 'My typical order is around ₹300-400 per order.' (Must include specific amount)",
        4: "Provide monthly spending: 'I spend around ₹5,000-6,000 per month on food delivery.' (Must include specific amount)",
        5: "Provide credit card info: 'I have one credit card but I'm not satisfied with the rewards.' (Must mention current cards)"
    }
    
    # Build context for user simulation
    if session_number == 1 and turn_number < len(session1_info):
        info_guidance = session1_info.get(turn_number, "")
        user_prompt = f"""You are a potential customer for a credit card. You're having a conversation with a sales agent.

Session 1: Discovery phase - you're learning about the card and sharing information about yourself.

Agent just said: "{agent_message}"

Previous conversation:
{conversation_history}

IMPORTANT: In this turn, you MUST include this exact information: {info_guidance}

Generate a natural, realistic user response. Be conversational but make sure to include ALL the specific details mentioned above.
Keep it brief (1-2 sentences max). The response must contain the exact information requested - don't be vague."""
    else:
        user_prompt = f"""You are a potential customer for a credit card. You're having a conversation with a sales agent.

Session {session_number} Context:
- Session 1: You're just learning about the card, be curious but not too eager
- Session 2: You're interested but have some questions about benefits
- Session 3: You're considering it but have concerns about fees or other aspects

Agent just said: "{agent_message}"

Previous conversation:
{conversation_history}

Generate a natural, realistic user response. Be conversational and human-like. 
Keep it brief (1-2 sentences max). Don't be overly enthusiastic or negative - be realistic.
Just respond naturally as a person would, without any special formatting."""

    try:
        response = user_llm.chat.completions.create(
            model=user_model,
            messages=[
                {"role": "system", "content": "You are a realistic potential customer. You MUST include all specific information requested in your response. Be natural but include exact details like location, job, spending amounts, etc."},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=150
        )
        user_response = response.choices[0].message.content.strip()
        # Clean up any quotes or formatting
        user_response = user_response.strip('"').strip("'").strip()
        
        # For Session 1, ensure we have the key information
        if session_number == 1 and turn_number == 1:
            # Ensure location and work are mentioned
            if "koramangala" not in user_response.lower() and "bangalore" not in user_response.lower() and "mumbai" not in user_response.lower():
                user_response += " I live in Koramangala, Bangalore."
            if "software engineer" not in user_response.lower() and "engineer" not in user_response.lower() and "work" not in user_response.lower():
                user_response += " I work as a software engineer."
        elif session_number == 1 and turn_number == 2:
            # Ensure frequency is mentioned
            if "times" not in user_response.lower() and "week" not in user_response.lower():
                user_response = "I order food about 3-4 times per week. " + user_response
        elif session_number == 1 and turn_number == 3:
            # Ensure order value is mentioned
            if "300" not in user_response and "400" not in user_response and "₹" not in user_response:
                user_response = "My typical order is around ₹300-400. " + user_response
        elif session_number == 1 and turn_number == 4:
            # Ensure monthly spending is mentioned
            if "5000" not in user_response and "6000" not in user_response and "month" not in user_response.lower():
                user_response = "I spend around ₹5,000-6,000 per month on food delivery. " + user_response
        
        return user_response
    except Exception as e:
        console.print(f"[yellow]Error generating user response: {e}[/yellow]")
        # Fallback responses with specific info
        fallbacks = {
            (1, 1): "I'm doing well, thanks! I live in Koramangala, Bangalore, and I work as a software engineer.",
            (1, 2): "I order food about 3-4 times per week from Swiggy.",
            (1, 3): "My typical order is around ₹300-400 per order.",
            (1, 4): "I spend around ₹5,000-6,000 per month on food delivery.",
            (1, 5): "I have one credit card but I'm not satisfied with the rewards."
        }
        return fallbacks.get((session_number, turn_number), "I see, let me think about that.")

def test_session_1_discovery():
    print_header("SESSION 1: Discovery (Monday)", "bold blue")
    
    agent = SalesAgent()
    user_id = "interactive_user_001"
    
    # Start session
    opening = agent.start_session(user_id, 1)
    print_agent(opening)
    time.sleep(0.5)
    
    conversation_history = f"Agent: {opening}\n"
    user_responses = []
    max_turns = 6
    
    for turn in range(max_turns):
        # Generate user response with turn-specific guidance
        user_msg = generate_user_response(
            opening if turn == 0 else agent.last_response, 
            conversation_history, 
            1, 
            turn_number=turn
        )
        user_responses.append(user_msg)
        print_user(user_msg)
        conversation_history += f"User: {user_msg}\n"
        time.sleep(0.3)
        
        # Get agent response
        result = agent.chat(user_msg)
        agent_response = result["response"]
        agent.last_response = agent_response
        print_agent(agent_response)
        conversation_history += f"Agent: {agent_response}\n"
        
        if result.get('safety_blocked'):
            console.print("[red]⚠️  Safety check blocked this response[/red]")
        
        time.sleep(0.5)
        
        # Check if user seems done
        if any(word in user_msg.lower() for word in ['thanks', 'bye', 'later', 'think about it']):
            break
    
    # Show what was stored
    console.print("\n[bold]What was stored in memory:[/bold]")
    facts = agent.storage.get_facts(user_id)
    implications = agent.storage.get_implications(user_id)
    
    console.print(f"  Facts extracted: {len(facts)}")
    for fact in facts[:8]:
        console.print(f"    - {fact['fact_type']}: {fact['value']}")
    
    console.print(f"\n  Implications computed: {len(implications)}")
    for impl in implications[:8]:
        if isinstance(impl['calculated_value'], (int, float)) and impl['calculated_value'] > 0:
            console.print(f"    - {impl['implication_type']}: ₹{impl['calculated_value']:.2f}")
        elif not isinstance(impl['calculated_value'], (int, float)):
            console.print(f"    - {impl['implication_type']}: {impl['calculated_value']}")
    
    return agent, user_id, conversation_history

def test_session_2_personalized_pitch(user_id, prev_history):
    print_header("SESSION 2: Personalized Pitch (Wednesday)", "bold green")
    
    agent2 = SalesAgent()
    
    opening = agent2.start_session(user_id, 2)
    print_agent(opening)
    time.sleep(0.5)
    
    conversation_history = prev_history + f"\nAgent: {opening}\n"
    agent2.last_response = opening
    
    # User asks about benefits
    user_msg = generate_user_response(opening, conversation_history, 2)
    print_user(user_msg)
    conversation_history += f"User: {user_msg}\n"
    time.sleep(0.3)
    
    result = agent2.chat(user_msg)
    agent_response = result["response"]
    agent2.last_response = agent_response
    print_agent(agent_response)
    conversation_history += f"Agent: {agent_response}\n"
    
    # Show context that was retrieved
    console.print("\n[bold]Context retrieved for Session 2:[/bold]")
    context = agent2.retriever.get_context_for_session(user_id, 2)
    console.print(Panel(context["synthesized_context"], title="Synthesized Context", border_style="yellow"))
    
    # One more exchange
    time.sleep(0.5)
    user_msg2 = generate_user_response(agent_response, conversation_history, 2)
    print_user(user_msg2)
    conversation_history += f"User: {user_msg2}\n"
    time.sleep(0.3)
    
    result2 = agent2.chat(user_msg2)
    agent2.last_response = result2["response"]
    print_agent(result2["response"])
    conversation_history += f"Agent: {result2['response']}\n"
    
    return agent2, user_id, conversation_history

def test_session_3_objection_handling(user_id, prev_history):
    print_header("SESSION 3: Objection Handling (Friday)", "bold yellow")
    
    agent3 = SalesAgent()
    
    opening = agent3.start_session(user_id, 3)
    print_agent(opening)
    time.sleep(0.5)
    
    conversation_history = prev_history + f"\nAgent: {opening}\n"
    agent3.last_response = opening
    
    # User raises concern/objection
    user_msg = generate_user_response(opening, conversation_history, 3)
    print_user(user_msg)
    conversation_history += f"User: {user_msg}\n"
    time.sleep(0.3)
    
    result = agent3.chat(user_msg)
    agent_response = result["response"]
    agent3.last_response = agent_response
    print_agent(agent_response)
    conversation_history += f"Agent: {agent_response}\n"
    
    # Show context that was retrieved
    console.print("\n[bold]Context retrieved for Session 3:[/bold]")
    context = agent3.retriever.get_context_for_session(user_id, 3, query=user_msg)
    console.print(Panel(context["synthesized_context"], title="Synthesized Context", border_style="yellow"))
    console.print(f"  Context length: {len(context['synthesized_context'])} characters")
    console.print(f"  Token count (approx): {len(context['synthesized_context']) // 4} tokens")
    
    # One more exchange
    time.sleep(0.5)
    user_msg2 = generate_user_response(agent_response, conversation_history, 3)
    print_user(user_msg2)
    time.sleep(0.3)
    
    result2 = agent3.chat(user_msg2)
    print_agent(result2["response"])
    
    return agent3

def main():
    print_header("CONVERSATIONAL SALES AGENT - INTERACTIVE DEMO", "bold cyan")
    console.print("I (the AI) am acting as the user, generating realistic responses using LLM")
    console.print("This demonstrates the full conversation flow with natural interactions\n")
    
    try:
        # Test Session 1: Discovery
        agent1, user_id, history = test_session_1_discovery()
        
        console.print("\n[bold]Continuing to Session 2...[/bold]\n")
        time.sleep(2)
        
        # Test Session 2: Personalized Pitch
        agent2, user_id, history = test_session_2_personalized_pitch(user_id, history)
        
        console.print("\n[bold]Continuing to Session 3...[/bold]\n")
        time.sleep(2)
        
        # Test Session 3: Objection Handling
        agent3 = test_session_3_objection_handling(user_id, history)
        
        # Final summary
        print_header("DEMO COMPLETE", "bold green")
        console.print("[green]✅ All sessions completed successfully![/green]")
        console.print("\n[bold]Key Demonstrations:[/bold]")
        console.print("  1. Natural conversation flow with LLM-generated user responses")
        console.print("  2. Memory extraction and storage in Session 1")
        console.print("  3. Context retrieval and personalization in Session 2")
        console.print("  4. Focused context retrieval and objection handling in Session 3")
        console.print("  5. Real-time conversation with realistic user behavior")
        
    except Exception as e:
        console.print(f"\n[bold red]Error:[/bold red] {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
