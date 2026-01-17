import os
import sys
from dotenv import load_dotenv

def check_setup():
    print("Checking setup...\n")
    
    # Check .env file
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key:
        print("❌ GROQ_API_KEY not set")
        print("   Please set GROQ_API_KEY environment variable")
        return False
    else:
        print("✅ GROQ_API_KEY is set")
    
    # Check dependencies
    try:
        import openai
        print("✅ openai installed")
    except ImportError:
        print("❌ openai not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    try:
        import chromadb
        print("✅ chromadb installed")
    except ImportError:
        print("❌ chromadb not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    try:
        import sqlalchemy
        print("✅ sqlalchemy installed")
    except ImportError:
        print("❌ sqlalchemy not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    try:
        import rich
        print("✅ rich installed")
    except ImportError:
        print("❌ rich not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    # Test API connection
    print("\nTesting Groq API connection...")
    try:
        from openai import OpenAI
        from config import GROQ_BASE_URL, GROQ_MODEL
        client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": "Say 'Hello' if you can read this."}]
        )
        if response.choices[0].message.content:
            print("✅ Groq API connection successful")
        else:
            print("⚠️  API responded but with no text")
    except Exception as e:
        print(f"❌ Groq API connection failed: {e}")
        return False
    
    print("\n✅ Setup complete! You can run: python cli_demo.py")
    return True

if __name__ == "__main__":
    success = check_setup()
    sys.exit(0 if success else 1)
