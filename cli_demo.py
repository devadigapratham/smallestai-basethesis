from typing import Dict
from agent.sales_agent import SalesAgent
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
import sys

console = Console()

def print_welcome():
    console.print("\n" + "="*70, style="bold cyan")
    console.print("  HDFC Bank Swiggy Credit Card - Conversational Sales Agent", style="bold cyan")
    console.print("  Intelligent Memory System Demo", style="bold cyan")
    console.print("="*70 + "\n", style="bold cyan")

def print_session_header(session_number: int):
    sessions = {
        1: ("Monday - Discovery", "blue"),
        2: ("Wednesday - Tailored Pitch", "green"),
        3: ("Friday - Objection Handling", "yellow")
    }
    name, color = sessions[session_number]
    console.print(f"\n{'='*70}", style=color)
    console.print(f"  Session {session_number}: {name}", style=f"bold {color}")
    console.print(f"{'='*70}\n", style=color)

def print_agent_message(message: str):
    console.print(Panel(message, title="[bold green]Agent[/bold green]", border_style="green"))

def print_metrics(metrics: Dict):
    console.print("\n[bold]Session Metrics:[/bold]")
    console.print(f"  Token Count: {metrics.get('token_count', 0)}")
    console.print(f"  Retrieval Latency: {metrics.get('retrieval_latency_ms', 0):.2f} ms")
    console.print(f"  Generation Latency: {metrics.get('generation_latency_ms', 0):.2f} ms")
    console.print(f"  Total Latency: {metrics.get('total_latency_ms', 0):.2f} ms")

def run_session(agent: SalesAgent, user_id: str, session_number: int):
    print_session_header(session_number)
    
    # Start session
    opening = agent.start_session(user_id, session_number)
    print_agent_message(opening)
    
    # Conversation loop
    while True:
        try:
            user_input = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
            
            if user_input.lower() in ['exit', 'quit', 'end']:
                console.print("\n[bold yellow]Ending session...[/bold yellow]")
                break
            
            if not user_input:
                continue
            
            # Get response
            result = agent.chat(user_input)
            
            if "error" in result:
                console.print(f"[bold red]Error:[/bold red] {result['error']}")
                continue
            
            print_agent_message(result["response"])
            
            # Show metrics (optional, can be toggled)
            if "--metrics" in sys.argv:
                print_metrics(result)
        
        except KeyboardInterrupt:
            console.print("\n\n[bold yellow]Session interrupted.[/bold yellow]")
            break
        except Exception as e:
            console.print(f"\n[bold red]Error:[/bold red] {str(e)}")
            break

def main():
    print_welcome()
    
    # Check for API key
    from config import GROQ_API_KEY
    if not GROQ_API_KEY:
        console.print("[bold red]Error:[/bold red] GROQ_API_KEY not set")
        console.print("Please set GROQ_API_KEY environment variable or update config.py")
        return
    
    # Initialize agent
    agent = SalesAgent()
    user_id = "demo_user_001"
    
    console.print("[bold]Demo Mode:[/bold] Simulating 3 sessions over 4 days\n")
    console.print("You can interact naturally with the agent in each session.")
    console.print("Type 'exit' or 'quit' to end a session.\n")
    
    # Run all 3 sessions
    for session_num in [1, 2, 3]:
        run_session(agent, user_id, session_num)
        
        if session_num < 3:
            console.print("\n[bold]Press Enter to continue to next session...[/bold]")
            input()
    
    # Final metrics
    console.print("\n" + "="*70)
    console.print("[bold]Final Session Metrics:[/bold]")
    final_metrics = agent.get_session_metrics()
    console.print(f"  Context Token Count: {final_metrics.get('context_token_count', 0)}")
    console.print(f"  Total Facts Stored: {final_metrics.get('facts_count', 0)}")
    console.print(f"  Total Implications: {final_metrics.get('implications_count', 0)}")
    console.print("="*70 + "\n")
    
    console.print("[bold green]Demo complete![/bold green]\n")

if __name__ == "__main__":
    main()
