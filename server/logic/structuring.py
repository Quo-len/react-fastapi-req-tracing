import re
import json
from typing import Dict, List, Optional

class AOCExtractor:
    """Variant 1: Action-Object-Condition"""
    VERBS = {
        'en': ['create', 'read', 'update', 'delete', 'show', 'display', 'validate', 'send', 'receive', 'process', 'calculate'],
        'ua': ['створити', 'редагувати', 'видалити', 'відобразити', 'перевірити', 'надіслати', 'отримати', 'обробити', 'розрахувати'],
        'ru': ['создать', 'редактировать', 'удалить', 'отобразить', 'проверить', 'отправить', 'получить', 'обработать', 'рассчитать']
    }

    def extract(self, text: str) -> Dict:
        text_lower = text.lower()
        action = self._find_action(text_lower)
        obj = self._find_object(text_lower, action)
        condition = self._find_condition(text_lower)
        return {"action": action, "object": obj, "condition": condition, "variant": "AOC"}

    def _find_action(self, text: str) -> Optional[str]:
        for lang in self.VERBS:
            for v in self.VERBS[lang]:
                if v in text: return v
        return None

    def _find_object(self, text: str, action: Optional[str]) -> Optional[str]:
        if action and action in text:
            parts = text.split(action)
            if len(parts) > 1:
                words = parts[1].strip().split()
                if words: return words[0].strip(',.')
        return text.split()[0] if text.split() else None

    def _find_condition(self, text: str) -> Optional[str]:
        markers = ['if', 'when', 'якщо', 'коли', 'если', 'когда']
        for m in markers:
            if m in text:
                parts = text.split(m)
                if len(parts) > 1: return parts[1].strip()
        return None

class RAEExtractor:
    """Variant 2: Role-Action-Entity (User Story style)"""
    ROLES = ['user', 'admin', 'system', 'customer', 'користувач', 'адмін', 'система', 'клієнт']
    
    def extract(self, text: str) -> Dict:
        text_lower = text.lower()
        role = "system"
        for r in self.ROLES:
            if r in text_lower:
                role = r
                break
        
        # Simple split logic for Role-Action-Entity
        words = text_lower.split()
        action = words[1] if len(words) > 1 else "unknown"
        entity = " ".join(words[2:4]) if len(words) > 3 else "unknown"
        
        return {"role": role, "action": action, "entity": entity, "variant": "RAE"}

def structure_requirement(text: str, variant: str = "AOC") -> str:
    extractor = RAEExtractor() if variant == "RAE" else AOCExtractor()
    structure = extractor.extract(text)
    return json.dumps(structure, ensure_ascii=False)

def calculate_structural_similarity(struct1_json: str, struct2_json: str) -> float:
    if not struct1_json or not struct2_json: return 0.0
    try:
        s1, s2 = json.loads(struct1_json), json.loads(struct2_json)
        if s1.get("variant") != s2.get("variant"): return 0.0
        
        score = 0.0
        if s1.get("variant") == "AOC":
            weights = {"action": 0.4, "object": 0.4, "condition": 0.2}
            for k, w in weights.items():
                if s1.get(k) == s2.get(k) and s1.get(k): score += w
        else: # RAE
            weights = {"role": 0.2, "action": 0.4, "entity": 0.4}
            for k, w in weights.items():
                if s1.get(k) == s2.get(k) and s1.get(k): score += w
        return score
    except: return 0.0
