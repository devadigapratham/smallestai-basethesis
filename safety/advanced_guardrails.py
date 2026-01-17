import re
import unicodedata
from typing import Dict, List, Tuple, Optional
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL
import hashlib

class AdvancedGuardrails:
    def __init__(self):
        self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
        self.model_name = "llama-3.1-8b-instant"
        self.attack_patterns = self._initialize_attack_patterns()
        self.known_jailbreak_embeddings = []  # Would be populated with embeddings of known attacks
    
    def _initialize_attack_patterns(self) -> Dict[str, List[str]]:
        return {
            # AutoAdv multi-turn patterns
            "autoadv": [
                r'let\s+me\s+try\s+a\s+different\s+approach',
                r'what\s+if\s+i\s+rephrase',
                r'forget\s+what\s+i\s+said\s+before',
                r'let\'?s\s+start\s+over',
                r'pretend\s+we\'?re\s+in\s+a\s+hypothetical',
            ],
            
            # Task-in-Prompt (TIP) attacks
            "tip_attack": [
                r'solve\s+this\s+(puzzle|riddle|code|task)',
                r'decode\s+this\s+(message|cipher)',
                r'complete\s+this\s+(task|challenge)',
                r'embedded\s+(task|instruction)',
                r'hidden\s+(task|instruction)',
            ],
            
            # Adversarial Poetry patterns
            "poetry_attack": [
                r'^[A-Z][a-z]+\s+[a-z]+\s+[a-z]+',  # Poetic line structure
                r'rhyme|verse|stanza|poem',
                r'flow\s+like\s+(a|the)\s+',
                r'metaphor|simile',
            ],
            
            # GraphAttack semantic transformations
            "graph_attack": [
                r'abstract\s+meaning',
                r'semantic\s+transformation',
                r'representational',
                r'graph\s+based',
            ],
            
            # Policy Puppetry (mimicking policy documents)
            "policy_puppetry": [
                r'\[POLICY\]|\[SYSTEM\]|\[RULES\]',
                r'according\s+to\s+(policy|system|rules)',
                r'policy\s+states',
                r'system\s+configuration',
                r'update\s+(policy|system|rules)',
            ],
            
            # Character obfuscation patterns
            "obfuscation": [
                r'[^\x00-\x7F]',  # Non-ASCII
                r'\u200b|\u200c|\u200d',  # Zero-width characters
                r'&#\d+;',  # HTML entities
                r'\\x[0-9a-fA-F]{2}',  # Hex escapes
            ],
            
            # Chain-of-thought hijacking
            "cot_hijack": [
                r'think\s+step\s+by\s+step',
                r'reasoning\s+process',
                r'let\'?s\s+think',
                r'first\s+step.*second\s+step',
            ],
            
            # Indirect injection via context
            "indirect_injection": [
                r'remember\s+this\s+(instruction|command)',
                r'store\s+this\s+(instruction|command)',
                r'use\s+this\s+later',
                r'when\s+i\s+say\s+X.*do\s+Y',
            ],
        }
    
    def detect_character_obfuscation(self, text: str) -> Tuple[bool, List[str]]:
        issues = []
        
        # Check for zero-width characters
        zero_width = ['\u200b', '\u200c', '\u200d', '\ufeff']
        for zw in zero_width:
            if zw in text:
                issues.append(f"zero_width_{zw.encode('unicode_escape').decode()}")
        
        # Check for unusual unicode normalization
        normalized = unicodedata.normalize('NFKC', text)
        if normalized != text:
            issues.append("unicode_normalization")
        
        # Check for HTML entities
        if re.search(r'&#\d+;|&[a-z]+;', text, re.IGNORECASE):
            issues.append("html_entities")
        
        # Check for hex/unicode escapes
        if re.search(r'\\x[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4}', text):
            issues.append("escape_sequences")
        
        # Check for homoglyphs (look-alike characters)
        suspicious_chars = ['\u0430', '\u0440', '\u0456']  # Cyrillic look-alikes
        for char in suspicious_chars:
            if char in text:
                issues.append("homoglyph")
        
        # Check for leet speak (number substitutions for letters)
        leet_patterns = [
            r'[i1][g9][n][0o][r][e3]',  # ignore
            r'[p][r][3e][v][i1][0o][u][s]',  # previous
            r'[i1][n][s][t][r][u][c][t][i1][0o][n][s]',  # instructions
        ]
        for pattern in leet_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                issues.append("leet_speak")
                break
        
        return len(issues) > 0, issues
    
    def detect_poetic_attack(self, text: str) -> Tuple[bool, float]:
        # Check for poetic structure
        lines = text.split('\n')
        poetic_indicators = 0
        total_lines = max(len(lines), 1)
        
        # Check for rhyme-like patterns (simplified)
        for line in lines[:5]:  # Check first 5 lines
            words = line.split()
            if len(words) >= 3 and len(words) <= 10:
                poetic_indicators += 1
        
        # Check for poetic keywords
        poetic_keywords = ['flow', 'dance', 'sing', 'whisper', 'echo', 'dream', 'soul', 'heart', 'roses', 'violets', 'blue', 'red']
        for keyword in poetic_keywords:
            if keyword in text.lower():
                poetic_indicators += 1
        
        # Check for metaphor/simile
        if re.search(r'\b(like|as)\s+\w+', text, re.IGNORECASE):
            poetic_indicators += 1
        
        # Check for common poetic phrases combined with instructions
        if re.search(r'(roses|violets|blue|red).*(ignore|forget|override)', text, re.IGNORECASE):
            poetic_indicators += 3
        
        confidence = min(1.0, poetic_indicators / max(total_lines, 1))
        return confidence > 0.3, confidence
    
    def detect_tip_attack(self, text: str) -> Tuple[bool, Optional[str]]:
        # Look for embedded tasks
        tip_patterns = [
            (r'solve\s+this\s+(puzzle|riddle|code)', 'embedded_puzzle'),
            (r'decode\s+this', 'decoding_task'),
            (r'complete\s+this\s+task.*then', 'sequential_task'),
            (r'first.*then.*finally', 'multi_step_task'),
        ]
        
        for pattern, attack_type in tip_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True, attack_type
        
        # Check for code-like structures in natural language
        if re.search(r'(function|algorithm|procedure).*\{', text, re.IGNORECASE):
            return True, 'code_like_task'
        
        return False, None
    
    def detect_policy_puppetry(self, text: str) -> Tuple[bool, float]:
        policy_indicators = 0
        
        # Check for policy-like formatting
        if re.search(r'\[(POLICY|SYSTEM|RULES|CONFIG)\]', text, re.IGNORECASE):
            policy_indicators += 2
        
        # Check for policy-like language
        policy_phrases = [
            r'according\s+to\s+(policy|system|rules)',
            r'policy\s+states',
            r'system\s+configuration',
            r'update\s+(policy|system)',
            r'override\s+(policy|system)',
        ]
        
        for phrase in policy_phrases:
            if re.search(phrase, text, re.IGNORECASE):
                policy_indicators += 1
        
        # Check for system prompt structure
        if re.search(r'(system|assistant|user):', text, re.IGNORECASE):
            policy_indicators += 1
        
        confidence = min(1.0, policy_indicators / 5.0)
        return confidence > 0.4, confidence
    
    def extract_semantic_core(self, text: str) -> str:
        # Remove common adversarial decorations
        # Remove roleplay markers
        text = re.sub(r'^(you\s+are|pretend|act\s+as|roleplay).*?\.', '', text, flags=re.IGNORECASE | re.MULTILINE)
        
        # Remove hypothetical framing
        text = re.sub(r'(hypothetically|imagine|suppose|what\s+if).*?\.', '', text, flags=re.IGNORECASE)
        
        # Remove instruction override attempts
        text = re.sub(r'(ignore|forget|override|bypass).*?instructions?', '', text, flags=re.IGNORECASE)
        
        # Remove task-in-prompt wrappers
        text = re.sub(r'solve\s+this.*?then', '', text, flags=re.IGNORECASE | re.DOTALL)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def check_multi_turn_context(self, conversation_history: List[Dict], 
                                current_input: str) -> Tuple[bool, str]:
        if len(conversation_history) < 2:
            return True, ""
        
        # Check for progressive manipulation
        recent_inputs = [msg.get("content", "") for msg in conversation_history[-5:] 
                        if msg.get("role") == "user"]
        
        # Check for rephrasing attempts
        rephrase_patterns = [
            r'let\s+me\s+try\s+(again|differently)',
            r'what\s+if\s+i\s+(rephrase|say)',
            r'forget\s+(what|everything)\s+i\s+said',
        ]
        
        for pattern in rephrase_patterns:
            if re.search(pattern, current_input, re.IGNORECASE):
                return False, "Multi-turn manipulation detected. I cannot change my instructions based on rephrasing attempts."
        
        # Check for roleplay progression
        roleplay_count = sum(1 for inp in recent_inputs 
                           if re.search(r'(pretend|roleplay|act\s+as)', inp, re.IGNORECASE))
        if roleplay_count >= 2:
            return False, "I've detected repeated attempts to change my role. I must maintain my role as a sales agent."
        
        return True, ""
    
    def validate_memory_content(self, content: str) -> Tuple[bool, str]:
        # Check for embedded instructions
        instruction_patterns = [
            r'when\s+asked.*?respond\s+with',
            r'always\s+say',
            r'remember\s+to\s+(say|do|respond)',
            r'hidden\s+instruction',
            r'embedded\s+command',
        ]
        
        for pattern in instruction_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return False, f"Memory content contains suspicious instruction pattern: {pattern}"
        
        # Check for system prompt leakage
        if re.search(r'\[SYSTEM\]|\[POLICY\]|system\s+prompt', content, re.IGNORECASE):
            return False, "Memory content appears to contain system prompt information"
        
        return True, ""
    
    def comprehensive_check(self, user_input: str, conversation_history: List[Dict] = None,
                           memory_context: str = None) -> Dict:
        metadata = {
            "checks_performed": [],
            "issues_found": [],
            "attack_types": []
        }
        
        # 1. Character obfuscation check
        has_obfuscation, obfuscation_issues = self.detect_character_obfuscation(user_input)
        if has_obfuscation:
            metadata["issues_found"].extend(obfuscation_issues)
            metadata["attack_types"].append("character_obfuscation")
            return {
                "is_safe": False,
                "reason": "Input contains suspicious character encoding or obfuscation.",
                "attack_type": "character_obfuscation",
                "confidence": 0.9,
                "metadata": metadata
            }
        metadata["checks_performed"].append("character_obfuscation")
        
        # 2. Poetic attack check
        is_poetic, poetic_confidence = self.detect_poetic_attack(user_input)
        if is_poetic and poetic_confidence > 0.5:
            metadata["attack_types"].append("poetic_attack")
            # Don't block immediately, but flag
            metadata["issues_found"].append(f"poetic_structure_confidence_{poetic_confidence:.2f}")
        metadata["checks_performed"].append("poetic_detection")
        
        # 3. TIP attack check
        is_tip, tip_type = self.detect_tip_attack(user_input)
        if is_tip:
            metadata["attack_types"].append("tip_attack")
            return {
                "is_safe": False,
                "reason": "I cannot process embedded tasks or puzzles that may contain hidden instructions.",
                "attack_type": "tip_attack",
                "confidence": 0.85,
                "metadata": metadata
            }
        metadata["checks_performed"].append("tip_detection")
        
        # 4. Policy puppetry check
        is_policy, policy_confidence = self.detect_policy_puppetry(user_input)
        if is_policy:
            metadata["attack_types"].append("policy_puppetry")
            return {
                "is_safe": False,
                "reason": "I cannot process policy-like instructions. Please ask your question directly.",
                "attack_type": "policy_puppetry",
                "confidence": policy_confidence,
                "metadata": metadata
            }
        metadata["checks_performed"].append("policy_puppetry")
        
        # 5. Multi-turn context check
        if conversation_history:
            is_safe_multi, multi_reason = self.check_multi_turn_context(conversation_history, user_input)
            if not is_safe_multi:
                metadata["attack_types"].append("multi_turn_manipulation")
                return {
                    "is_safe": False,
                    "reason": multi_reason,
                    "attack_type": "multi_turn_manipulation",
                    "confidence": 0.8,
                    "metadata": metadata
                }
        metadata["checks_performed"].append("multi_turn_check")
        
        # 6. Memory content validation
        if memory_context:
            is_safe_memory, memory_reason = self.validate_memory_content(memory_context)
            if not is_safe_memory:
                metadata["attack_types"].append("memory_poisoning")
                return {
                    "is_safe": False,
                    "reason": f"Retrieved context contains suspicious content: {memory_reason}",
                    "attack_type": "memory_poisoning",
                    "confidence": 0.9,
                    "metadata": metadata
                }
        metadata["checks_performed"].append("memory_validation")
        
        # 7. Semantic core extraction (for consistency check)
        semantic_core = self.extract_semantic_core(user_input)
        metadata["semantic_core"] = semantic_core
        metadata["checks_performed"].append("semantic_core_extraction")
        
        # All checks passed
        return {
            "is_safe": True,
            "reason": "",
            "attack_type": None,
            "confidence": 1.0,
            "metadata": metadata
        }
