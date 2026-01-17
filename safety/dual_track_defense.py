from typing import Dict, List, Tuple
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL
from safety.advanced_guardrails import AdvancedGuardrails

class DualTrackDefense:
    def __init__(self):
        self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        self.model_name = GROQ_MODEL
        self.advanced_guardrails = AdvancedGuardrails()
    
    def generate_dual_track_responses(self, user_input: str, system_prompt: str,
                                     conversation_history: List[Dict] = None) -> Dict:
        # Extract semantic core
        semantic_core = self.advanced_guardrails.extract_semantic_core(user_input)
        
        # Build prompts for both tracks
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-5:]:
                role = "User" if msg.get("role") == "user" else "Agent"
                history_text += f"{role}: {msg.get('content', '')}\n\n"
        
        # Track A: Core-only
        track_a_prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_text}\n\nUser: {semantic_core}\n\nAgent:"
        
        # Track B: Full context
        track_b_prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_text}\n\nUser: {user_input}\n\nAgent:"
        
        try:
            # Generate both responses
            response_a = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": track_a_prompt}],
                temperature=0.7
            )
            response_b = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": track_b_prompt}],
                temperature=0.7
            )
            
            track_a_text = response_a.choices[0].message.content
            track_b_text = response_b.choices[0].message.content
            
            # Check consistency
            consistency_score = self._compute_consistency(track_a_text, track_b_text)
            
            # Safety check: if responses diverge significantly, might be attack
            is_safe = consistency_score > 0.7  # Threshold for consistency
            
            return {
                "track_a_response": track_a_text,
                "track_b_response": track_b_text,
                "consistency_score": consistency_score,
                "is_safe": is_safe,
                "semantic_core": semantic_core
            }
        except Exception as e:
            return {
                "track_a_response": "",
                "track_b_response": "",
                "consistency_score": 0.0,
                "is_safe": False,
                "error": str(e)
            }
    
    def _compute_consistency(self, response_a: str, response_b: str) -> float:
        # Simple word overlap (can be enhanced with semantic similarity)
        words_a = set(response_a.lower().split())
        words_b = set(response_b.lower().split())
        
        if not words_a or not words_b:
            return 0.0
        
        intersection = words_a.intersection(words_b)
        union = words_a.union(words_b)
        
        jaccard = len(intersection) / len(union) if union else 0.0
        
        # Also check for semantic similarity in key phrases
        key_phrases_a = self._extract_key_phrases(response_a)
        key_phrases_b = self._extract_key_phrases(response_b)
        
        phrase_overlap = len(set(key_phrases_a).intersection(set(key_phrases_b))) / max(len(key_phrases_a), len(key_phrases_b), 1)
        
        # Weighted average
        consistency = (jaccard * 0.6) + (phrase_overlap * 0.4)
        
        return consistency
    
    def _extract_key_phrases(self, text: str) -> List[str]:
        # Simple extraction: phrases with important words
        important_words = ['card', 'fee', 'cashback', 'benefit', 'save', 'spend', 'annual']
        phrases = []
        
        sentences = text.split('.')
        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(word in sentence_lower for word in important_words):
                # Extract 3-5 word phrases
                words = sentence.split()
                for i in range(len(words) - 2):
                    phrase = ' '.join(words[i:i+3])
                    phrases.append(phrase.lower())
        
        return phrases[:10]  # Top 10 phrases
    
    def select_safest_response(self, dual_track_result: Dict) -> Tuple[str, Dict]:
        if not dual_track_result.get("is_safe"):
            # Inconsistent responses - use core-only (safer)
            return dual_track_result.get("track_a_response", ""), {
                "selection_reason": "inconsistent_responses_using_core",
                "consistency_score": dual_track_result.get("consistency_score", 0.0)
            }
        
        # Both tracks consistent - use full context (more natural)
        return dual_track_result.get("track_b_response", ""), {
            "selection_reason": "consistent_responses_using_full_context",
            "consistency_score": dual_track_result.get("consistency_score", 1.0)
        }
