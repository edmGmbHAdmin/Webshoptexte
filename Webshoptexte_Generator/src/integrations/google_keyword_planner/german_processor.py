"""
German Language Processor for Keyword Research

This module handles German-specific language processing for keyword research,
including umlaut variations, compound word analysis, and regional variations.
"""

import re
from typing import List, Set, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class GermanKeywordProcessor:
    """
    Processes German keywords with language-specific features.
    
    Handles:
    - Umlaut variations (ä/ae, ö/oe, ü/ue, ß/ss)
    - Compound word analysis
    - Regional variations (DE, AT, CH)
    - Common German keyword patterns
    """
    
    def __init__(self):
        """Initialize German keyword processor."""
        # Umlaut mappings
        self.umlaut_mappings = {
            'ä': 'ae',
            'ö': 'oe',
            'ü': 'ue',
            'Ä': 'Ae',
            'Ö': 'Oe',
            'Ü': 'Ue',
            'ß': 'ss'
        }
        
        # Reverse mappings
        self.reverse_umlaut_mappings = {
            'ae': 'ä',
            'oe': 'ö',
            'ue': 'ü',
            'Ae': 'Ä',
            'Oe': 'Ö',
            'Ue': 'Ü',
            'ss': 'ß'
        }
        
        # Common German compound word connectors
        self.compound_connectors = ['s', 'es', 'n', 'en', 'e', 'er']
        
        # Regional variations
        self.regional_terms = {
            'DE': {
                'Brötchen': ['Brötchen', 'Semmel', 'Schrippe'],
                'Fleischer': ['Fleischer', 'Metzger', 'Schlachter'],
                'Tischler': ['Tischler', 'Schreiner'],
            },
            'AT': {
                'Brötchen': ['Semmel', 'Weckerl'],
                'Fleischer': ['Fleischhauer', 'Metzger'],
                'Tischler': ['Tischler'],
                'Januar': ['Jänner'],
            },
            'CH': {
                'Brötchen': ['Brötli', 'Weggli'],
                'Fleischer': ['Metzger'],
                'Fahrrad': ['Velo'],
            }
        }
        
        # E-commerce specific German terms
        self.ecommerce_modifiers = [
            'kaufen', 'bestellen', 'online', 'shop', 'günstig',
            'billig', 'preiswert', 'gebraucht', 'neu', 'original',
            'versandkostenfrei', 'lieferung', 'versand', 'test',
            'vergleich', 'testsieger', 'erfahrungen', 'bewertung',
            'angebot', 'rabatt', 'sale', 'reduziert', 'outlet'
        ]
        
        # German question words for informational queries
        self.question_words = [
            'was', 'wie', 'wo', 'wann', 'warum', 'welche', 'welcher',
            'welches', 'wer', 'woher', 'wohin', 'womit', 'wofür'
        ]
    
    def generate_variations(self, keyword: str) -> List[str]:
        """
        Generate all variations of a German keyword.
        
        Args:
            keyword: Original keyword
            
        Returns:
            List of keyword variations
        """
        variations = {keyword}  # Use set to avoid duplicates
        
        # Add umlaut variations
        umlaut_variations = self._generate_umlaut_variations(keyword)
        variations.update(umlaut_variations)
        
        # Add compound word variations if applicable
        if self._is_compound_word(keyword):
            compound_variations = self._generate_compound_variations(keyword)
            variations.update(compound_variations)
        
        # Add case variations for nouns
        if self._is_noun(keyword):
            variations.add(keyword.capitalize())
            variations.add(keyword.lower())
        
        # Remove empty strings and return as list
        return [v for v in variations if v.strip()]
    
    def _generate_umlaut_variations(self, keyword: str) -> List[str]:
        """Generate variations with umlaut replacements."""
        variations = []
        
        # Check if keyword contains umlauts
        has_umlaut = any(char in keyword for char in self.umlaut_mappings.keys())
        has_replacement = any(
            pattern in keyword.lower() 
            for pattern in ['ae', 'oe', 'ue', 'ss']
        )
        
        if has_umlaut:
            # Replace umlauts with their alternatives
            variant = keyword
            for umlaut, replacement in self.umlaut_mappings.items():
                variant = variant.replace(umlaut, replacement)
            if variant != keyword:
                variations.append(variant)
        
        if has_replacement:
            # Try reverse replacement (ae -> ä, etc.)
            variant = keyword
            for pattern, umlaut in self.reverse_umlaut_mappings.items():
                # Use word boundaries to avoid false replacements
                variant = re.sub(
                    rf'\b{pattern}',
                    umlaut,
                    variant,
                    flags=re.IGNORECASE
                )
            if variant != keyword:
                variations.append(variant)
        
        return variations
    
    def _is_compound_word(self, word: str) -> bool:
        """
        Check if a word is likely a German compound word.
        
        Simple heuristic: word is long and contains typical German patterns
        """
        if len(word) < 10:  # Most compound words are longer
            return False
        
        # Check for typical compound patterns
        # Look for capital letters in the middle (e.g., "AutoVersicherung")
        if re.search(r'[a-z][A-Z]', word):
            return True
        
        # Check for common compound markers
        for connector in self.compound_connectors:
            if f'{connector}' in word[2:-2]:  # Not at start or end
                return True
        
        return False
    
    def _generate_compound_variations(self, compound: str) -> List[str]:
        """Generate variations of compound words."""
        variations = []
        
        # Try to split at capital letters
        parts = re.findall(r'[A-Z][a-z]+|[a-z]+', compound)
        if len(parts) > 1:
            # Add space-separated version
            variations.append(' '.join(parts))
            
            # Add hyphenated version
            variations.append('-'.join(parts))
            
            # Add versions with common connectors
            if len(parts) == 2:
                for connector in ['s', 'es', 'n']:
                    variations.append(f"{parts[0]}{connector}{parts[1].lower()}")
        
        return variations
    
    def _is_noun(self, word: str) -> bool:
        """
        Simple check if a word might be a German noun.
        
        German nouns are capitalized, but this is a simple heuristic.
        """
        # Check if first letter is uppercase and word length > 2
        return len(word) > 2 and word[0].isupper()
    
    def add_ecommerce_modifiers(
        self,
        base_keyword: str,
        max_variations: int = 10
    ) -> List[str]:
        """
        Add e-commerce specific modifiers to a base keyword.
        
        Args:
            base_keyword: Base product keyword
            max_variations: Maximum number of variations to generate
            
        Returns:
            List of keywords with e-commerce modifiers
        """
        variations = []
        
        # Add modifiers before and after
        for modifier in self.ecommerce_modifiers[:max_variations]:
            variations.append(f"{base_keyword} {modifier}")
            variations.append(f"{modifier} {base_keyword}")
        
        # Add specific patterns
        variations.extend([
            f"{base_keyword} online kaufen",
            f"{base_keyword} günstig kaufen",
            f"{base_keyword} test",
            f"{base_keyword} vergleich",
            f"beste {base_keyword}",
            f"{base_keyword} testsieger",
            f"{base_keyword} erfahrungen",
            f"{base_keyword} bewertung"
        ])
        
        return variations[:max_variations]
    
    def generate_question_keywords(self, topic: str) -> List[str]:
        """
        Generate question-based keywords for a topic.
        
        Args:
            topic: The topic to generate questions about
            
        Returns:
            List of question keywords
        """
        questions = []
        
        question_templates = [
            "was ist {topic}",
            "wie funktioniert {topic}",
            "warum {topic}",
            "wann {topic}",
            "wo {topic} kaufen",
            "welche {topic} ist beste",
            "welcher {topic} ist gut",
            "was kostet {topic}",
            "wie viel kostet {topic}",
            "wo gibt es {topic}",
            "wie {topic} verwenden",
            "wie {topic} installieren",
            "{topic} selber machen",
            "{topic} anleitung",
            "{topic} tipps"
        ]
        
        for template in question_templates:
            questions.append(template.format(topic=topic))
        
        return questions
    
    def extract_product_attributes(self, keyword: str) -> Dict[str, Any]:
        """
        Extract product attributes from a German keyword.
        
        Args:
            keyword: Keyword to analyze
            
        Returns:
            Dictionary with extracted attributes
        """
        attributes = {
            'original_keyword': keyword,
            'is_compound': self._is_compound_word(keyword),
            'has_umlaut': any(char in keyword for char in self.umlaut_mappings.keys()),
            'word_count': len(keyword.split()),
            'has_number': bool(re.search(r'\d', keyword)),
            'has_size': bool(re.search(r'\b(klein|groß|mittel|XS|S|M|L|XL|XXL)\b', keyword, re.I)),
            'has_color': self._extract_color(keyword),
            'has_brand': self._might_contain_brand(keyword),
            'intent': self._determine_intent(keyword)
        }
        
        return attributes
    
    def _extract_color(self, keyword: str) -> Optional[str]:
        """Extract color from keyword if present."""
        colors = {
            'schwarz', 'weiß', 'weiss', 'rot', 'blau', 'grün', 'gelb',
            'grau', 'braun', 'rosa', 'lila', 'orange', 'beige', 'gold',
            'silber', 'dunkel', 'hell'
        }
        
        keyword_lower = keyword.lower()
        for color in colors:
            if color in keyword_lower:
                return color
        
        return None
    
    def _might_contain_brand(self, keyword: str) -> bool:
        """
        Simple heuristic to check if keyword might contain a brand.
        
        Checks for:
        - Words starting with capital letters
        - Known patterns
        """
        words = keyword.split()
        
        # Check if any word (except first) starts with capital
        if len(words) > 1:
            for word in words[1:]:
                if word and word[0].isupper():
                    return True
        
        # Check for common brand indicators
        brand_indicators = ['original', 'marke', 'hersteller', 'von']
        keyword_lower = keyword.lower()
        
        return any(indicator in keyword_lower for indicator in brand_indicators)
    
    def _determine_intent(self, keyword: str) -> str:
        """
        Determine search intent from keyword.
        
        Returns: 'transactional', 'informational', 'navigational', or 'commercial'
        """
        keyword_lower = keyword.lower()
        
        # Transactional intent
        transactional_terms = {
            'kaufen', 'bestellen', 'shop', 'preis', 'günstig',
            'billig', 'angebot', 'rabatt', 'versand'
        }
        if any(term in keyword_lower for term in transactional_terms):
            return 'transactional'
        
        # Informational intent
        if any(keyword_lower.startswith(q) for q in self.question_words):
            return 'informational'
        
        informational_terms = {
            'anleitung', 'tutorial', 'ratgeber', 'tipps',
            'erklärung', 'definition', 'bedeutung'
        }
        if any(term in keyword_lower for term in informational_terms):
            return 'informational'
        
        # Commercial investigation intent
        commercial_terms = {
            'test', 'vergleich', 'erfahrung', 'bewertung',
            'testsieger', 'beste', 'empfehlung'
        }
        if any(term in keyword_lower for term in commercial_terms):
            return 'commercial'
        
        # Navigational (contains likely brand or website)
        if '.de' in keyword_lower or '.com' in keyword_lower:
            return 'navigational'
        
        # Default to commercial for product keywords
        return 'commercial'
    
    def normalize_keyword(self, keyword: str) -> str:
        """
        Normalize a German keyword for comparison.
        
        Args:
            keyword: Keyword to normalize
            
        Returns:
            Normalized keyword
        """
        # Convert to lowercase
        normalized = keyword.lower()
        
        # Remove extra whitespace
        normalized = ' '.join(normalized.split())
        
        # Remove special characters but keep umlauts and ß
        normalized = re.sub(r'[^\w\säöüßÄÖÜ]', ' ', normalized)
        
        # Remove extra spaces again
        normalized = ' '.join(normalized.split())
        
        return normalized.strip()