import os
from dotenv import load_dotenv

load_dotenv()

# Groq API Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY environment variable is required. Set it with: export GROQ_API_KEY=your_key")

GROQ_MODEL = "llama-3.1-8b-instant"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# Card Details
CARD_DETAILS = {
    "name": "HDFC Bank Swiggy Credit Card",
    "cashback_rate": 0.10,  # 10%
    "free_delivery": True,
    "signup_bonus": 500,  # ₹500
    "annual_fee": 500,  # ₹500
    "fee_waiver_threshold": 50000,  # ₹50,000 annual spend
}

# Database paths
DB_PATH = "sales_agent.db"
CHROMA_DB_PATH = "chroma_db"

# Session configuration
SESSION_DATES = {
    1: "Monday",  # Discovery
    2: "Wednesday",  # Tailored Pitch
    3: "Friday",  # Objection Handling
}
