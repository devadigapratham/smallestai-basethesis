#!/usr/bin/env python3
"""
Demonstration of multi-user personalization
Shows how the system personalizes responses for different users
"""

from agent.sales_agent import SalesAgent
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

def demonstrate_personalization():
    console.print(Panel.fit(
        "[bold cyan]Multi-User Personalization Demo[/bold cyan]\n"
        "Showing how different users get personalized responses",
        border_style="cyan"
    ))
    
    # User 1: High spender from Bangalore
    console.print("\n[bold green]User 1: Raj (High Spender, Bangalore)[/bold green]")
    console.print("=" * 60)
    
    agent1 = SalesAgent()
    user1_id = "raj_bangalore_001"
    
    # Session 1
    console.print("\n[bold]Session 1 - Discovery:[/bold]")
    opening1 = agent1.start_session(user1_id, 1)
    console.print(f"Agent: {opening1}")
    
    agent1.chat("I live in Koramangala, Bangalore. I'm a software engineer at a tech company.")
    agent1.chat("I order food almost daily, around ₹400-500 per order. I'm pretty busy with work.")
    agent1.chat("I spend about ₹12,000-15,000 per month on food delivery.")
    
    # Session 2
    console.print("\n[bold]Session 2 - Personalized Pitch:[/bold]")
    agent1_session2 = SalesAgent()
    opening2 = agent1_session2.start_session(user1_id, 2)
    console.print(f"Agent: {opening2}")
    
    response2 = agent1_session2.chat("Tell me about the benefits")
    console.print(f"Agent: {response2['response'][:200]}...")
    
    # User 2: Moderate spender from Nashik
    console.print("\n\n[bold yellow]User 2: Priya (Moderate Spender, Nashik)[/bold yellow]")
    console.print("=" * 60)
    
    agent2 = SalesAgent()
    user2_id = "priya_nashik_002"
    
    # Session 1
    console.print("\n[bold]Session 1 - Discovery:[/bold]")
    opening1 = agent2.start_session(user2_id, 1)
    console.print(f"Agent: {opening1}")
    
    agent2.chat("I'm from Nashik, Maharashtra. I work as a teacher.")
    agent2.chat("I order food maybe 2-3 times a week, usually around ₹200-300 per order.")
    agent2.chat("I'm trying to save money, so I'm careful with my spending.")
    
    # Session 2
    console.print("\n[bold]Session 2 - Personalized Pitch:[/bold]")
    agent2_session2 = SalesAgent()
    opening2 = agent2_session2.start_session(user2_id, 2)
    console.print(f"Agent: {opening2}")
    
    response2 = agent2_session2.chat("Tell me about the benefits")
    console.print(f"Agent: {response2['response'][:200]}...")
    
    # User 3: Student from Mumbai
    console.print("\n\n[bold magenta]User 3: Arjun (Student, Mumbai)[/bold magenta]")
    console.print("=" * 60)
    
    agent3 = SalesAgent()
    user3_id = "arjun_mumbai_003"
    
    # Session 1
    console.print("\n[bold]Session 1 - Discovery:[/bold]")
    opening1 = agent3.start_session(user3_id, 1)
    console.print(f"Agent: {opening1}")
    
    agent3.chat("I'm a student in Mumbai, living in a hostel.")
    agent3.chat("I order food maybe once or twice a week, usually around ₹150-200 per order.")
    agent3.chat("I don't have a credit card yet, this would be my first one.")
    
    # Session 2
    console.print("\n[bold]Session 2 - Personalized Pitch:[/bold]")
    agent3_session2 = SalesAgent()
    opening2 = agent3_session2.start_session(user3_id, 2)
    console.print(f"Agent: {opening2}")
    
    response2 = agent3_session2.chat("Tell me about the benefits")
    console.print(f"Agent: {response2['response'][:200]}...")
    
    # Comparison Table
    console.print("\n\n[bold cyan]Personalization Comparison[/bold cyan]")
    console.print("=" * 60)
    
    table = Table(title="How Each User Gets Personalized Responses")
    table.add_column("User", style="cyan")
    table.add_column("Location", style="green")
    table.add_column("Spending Pattern", style="yellow")
    table.add_column("Personalized Focus", style="magenta")
    
    table.add_row(
        "Raj (Bangalore)",
        "Koramangala, Bangalore",
        "₹12k-15k/month (High)",
        "Fee waiver, maximum savings, premium benefits"
    )
    table.add_row(
        "Priya (Nashik)",
        "Nashik, Maharashtra",
        "₹2.4k-3.6k/month (Moderate)",
        "Budget-friendly, break-even calculation, value proposition"
    )
    table.add_row(
        "Arjun (Mumbai)",
        "Mumbai (Student)",
        "₹600-800/month (Low)",
        "First card, building credit, student-friendly"
    )
    
    console.print(table)
    
    console.print("\n[bold green]Key Points:[/bold green]")
    console.print("1. Each user has a unique [cyan]user_id[/cyan]")
    console.print("2. Memory is isolated per user (SQLite + mem0 filter by user_id)")
    console.print("3. Context retrieval is user-specific")
    console.print("4. Calculations are personalized (annual spend, savings, fee waiver)")
    console.print("5. Responses adapt to user's location, spending, and lifestyle")
    
    console.print("\n[bold yellow]How It Works:[/bold yellow]")
    console.print("• [cyan]Storage[/cyan]: Facts stored with user_id → isolated per user")
    console.print("• [cyan]Retrieval[/cyan]: get_facts(user_id) → only that user's data")
    console.print("• [cyan]Context[/cyan]: Synthesized from user-specific facts/implications")
    console.print("• [cyan]Response[/cyan]: LLM uses user's context → personalized pitch")

if __name__ == "__main__":
    try:
        demonstrate_personalization()
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        console.print("\nMake sure GROQ_API_KEY is set:")
        console.print("export GROQ_API_KEY=your_key_here")
