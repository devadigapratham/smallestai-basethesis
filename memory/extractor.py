from openai import OpenAI
from typing import Dict, List, Optional
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL, CARD_DETAILS
import json
import re

class MemoryExtractor:
    def __init__(self):
        self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        self.model_name = GROQ_MODEL
    
    def extract_facts(self, conversation_history: List[Dict]) -> Dict:
        conversation_text = self._format_conversation(conversation_history)
        
        prompt = f"""Analyze this conversation and extract structured facts about the prospect.

Extract the following information (return as JSON):
{{
    "location": "city/area if mentioned, else null",
    "living_situation": "living alone, with family, with roommates, etc. or null",
    "work_status": "employed, freelance, founder, student, etc. or null",
    "food_ordering_frequency": "number of times per week (e.g., 3-4) or null",
    "average_order_value": "average amount per order in rupees (e.g., 300-400) or null",
    "monthly_food_spend": "estimated monthly spending on food delivery in rupees or null",
    "financial_goals": "saving money, convenience, rewards, etc. or null",
    "budget_conscious": true/false/null,
    "current_credit_cards": "list of cards or 'none' or null",
    "card_satisfaction": "satisfied, unsatisfied, neutral, or null",
    "concerns": ["list of concerns mentioned"] or null
}}

Only extract information that is explicitly mentioned or clearly implied. Use null for missing information.
Return ONLY valid JSON, no additional text.

Conversation:
{conversation_text}
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that extracts structured information from conversations. Always return valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            # Extract JSON from response
            content = response.choices[0].message.content
            if not isinstance(content, str):
                content = str(content) if content is not None else "{}"
            text = content.strip()
            # Remove markdown code blocks if present
            text = re.sub(r'```json\n?', '', text)
            text = re.sub(r'```\n?', '', text)
            text = text.strip()
            
            facts = json.loads(text)
            return facts
        except Exception as e:
            print(f"Error extracting facts: {e}")
            return {}
    
    def compute_implications(self, facts: Dict) -> Dict:
        implications = {}
        
        # Calculate monthly and annual spending
        if facts.get("food_ordering_frequency") and facts.get("average_order_value"):
            freq = self._parse_frequency(facts["food_ordering_frequency"])
            order_value = self._parse_order_value(facts["average_order_value"])
            
            if freq and order_value:
                weekly_spend = freq * order_value
                monthly_spend = weekly_spend * 4.33  # Average weeks per month
                annual_spend = monthly_spend * 12
                
                implications["weekly_swiggy_spend"] = weekly_spend
                implications["monthly_swiggy_spend"] = monthly_spend
                implications["annual_swiggy_spend"] = annual_spend
                
                # Calculate savings potential
                annual_cashback = annual_spend * CARD_DETAILS["cashback_rate"]
                net_savings = annual_cashback - CARD_DETAILS["annual_fee"]
                if annual_spend >= CARD_DETAILS["fee_waiver_threshold"]:
                    net_savings = annual_cashback  # Fee waived
                
                implications["annual_cashback"] = annual_cashback
                implications["net_annual_savings"] = net_savings
                implications["fee_waiver_likely"] = annual_spend >= CARD_DETAILS["fee_waiver_threshold"]
                implications["months_to_break_even"] = (CARD_DETAILS["annual_fee"] / (monthly_spend * CARD_DETAILS["cashback_rate"])) if monthly_spend > 0 else None
        
        # Determine value proposition strength
        if implications.get("annual_swiggy_spend", 0) > 0:
            if implications["annual_swiggy_spend"] >= 50000:
                implications["value_proposition"] = "excellent"
            elif implications["annual_swiggy_spend"] >= 30000:
                implications["value_proposition"] = "strong"
            elif implications["annual_swiggy_spend"] >= 15000:
                implications["value_proposition"] = "moderate"
            else:
                implications["value_proposition"] = "weak"
        
        # Budget consciousness indicator
        implications["budget_conscious"] = facts.get("budget_conscious", False)
        implications["financial_goals"] = facts.get("financial_goals")
        
        return implications
    
    def _parse_frequency(self, freq_str: str) -> Optional[float]:
        if not freq_str:
            return None
        try:
            # Handle ranges like "3-4"
            if '-' in freq_str:
                parts = freq_str.split('-')
                return (float(parts[0]) + float(parts[1])) / 2
            return float(freq_str)
        except:
            return None
    
    def _parse_order_value(self, value_str: str) -> Optional[float]:
        if not value_str:
            return None
        try:
            # Remove currency symbols and extract numbers
            value_str = re.sub(r'[₹,rs]', '', value_str, flags=re.IGNORECASE)
            if '-' in value_str:
                parts = value_str.split('-')
                return (float(parts[0]) + float(parts[1])) / 2
            return float(value_str)
        except:
            return None
    
    def _format_conversation(self, conversation_history: List[Dict]) -> str:
        formatted = []
        for msg in conversation_history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            formatted.append(f"{role.upper()}: {content}")
        return "\n".join(formatted)
