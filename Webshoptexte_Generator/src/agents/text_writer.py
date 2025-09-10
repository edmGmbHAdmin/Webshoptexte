"""
Modul: Text Writer Agent
Beschreibung: Generierung von SEO-optimierten Produktbeschreibungen mit Keyword-Integration
Autor: Project Manager Coordinator
Datum: 2025-01-28
Version: 1.0.0
"""

import asyncio
import logging
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import json
from pathlib import Path
from collections import Counter
import random

from src.core.agent_base import BaseAgent, AgentStatus

logger = logging.getLogger(__name__)


class TextWriterAgent(BaseAgent):
    """
    Agent für die Generierung von SEO-optimierten Produkttexten.
    
    Verantwortlichkeiten:
    - Erstellung von Produktbeschreibungen
    - Natürliche Keyword-Integration
    - SEO-Optimierung
    - Template-basierte Textgenerierung
    - Mehrsprachige Unterstützung (Fokus: Deutsch)
    """
    
    # Text Templates für verschiedene Produkttypen
    TEMPLATES = {
        'standard': {
            'structure': [
                'introduction',
                'main_features',
                'technical_details',
                'benefits',
                'applications',
                'call_to_action'
            ],
            'min_length': 150,
            'max_length': 500
        },
        'technical': {
            'structure': [
                'technical_introduction',
                'specifications',
                'performance_data',
                'compatibility',
                'installation',
                'maintenance'
            ],
            'min_length': 200,
            'max_length': 600
        },
        'sales': {
            'structure': [
                'emotional_hook',
                'value_proposition',
                'key_benefits',
                'social_proof',
                'urgency',
                'strong_cta'
            ],
            'min_length': 150,
            'max_length': 400
        }
    }
    
    # SEO-Optimierungsregeln
    SEO_RULES = {
        'keyword_density': {
            'min': 0.015,  # 1.5%
            'max': 0.03,   # 3%
            'optimal': 0.02  # 2%
        },
        'keyword_placement': {
            'first_100_words': True,
            'headers': True,
            'last_paragraph': True
        },
        'readability': {
            'sentence_length_avg': 15,
            'sentence_length_max': 25,
            'paragraph_length_max': 100,
            'passive_voice_max': 0.2  # Max 20% passive voice
        }
    }
    
    def __init__(self, agent_id: str, name: str, config: Dict[str, Any]):
        """
        Initialize Text Writer Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            config: Agent configuration
        """
        super().__init__(agent_id, name, config)
        
        # Configuration
        self.settings = self.get_settings()
        self.language = self.settings.get('language', 'de')
        self.template_type = self.settings.get('template_type', 'standard')
        self.include_technical = self.settings.get('include_technical_details', True)
        self.keyword_strategy = self.settings.get('keyword_placement_strategy', 'natural')
        
        # Text generation settings
        self.min_length = self.settings.get('min_description_length', 150)
        self.max_length = self.settings.get('max_description_length', 500)
        self.target_keyword_density = self.settings.get('seo_keyword_density', 0.02)
        self.max_keyword_density = self.settings.get('max_keyword_density', 0.03)
        
        # Load text components
        self._load_text_components()
        
        # Statistics
        self.texts_generated = 0
        self.average_quality_score = 0
        self.keyword_integration_success_rate = 0
        
    def _load_text_components(self):
        """Load reusable text components and phrases"""
        # German phrases for different sections
        self.text_components = {
            'introductions': [
                "Das {product_name} ist ein hochwertiges {product_type}, das speziell für {application} entwickelt wurde.",
                "Mit dem {product_name} erhalten Sie ein {adjective} {product_type} für höchste Ansprüche.",
                "Entdecken Sie {product_name} - die {adjective} Lösung für {application}.",
                "Das {product_name} überzeugt durch {key_feature} und eignet sich ideal für {application}."
            ],
            'transitions': [
                "Darüber hinaus bietet",
                "Ein weiterer Vorteil ist",
                "Besonders hervorzuheben ist",
                "Zusätzlich verfügt über",
                "Des Weiteren zeichnet sich aus durch"
            ],
            'feature_descriptions': [
                "ausgezeichnete Qualität",
                "höchste Präzision",
                "lange Lebensdauer",
                "optimale Performance",
                "zuverlässige Funktion",
                "robuste Konstruktion",
                "wartungsarmer Betrieb",
                "einfache Montage"
            ],
            'benefits': [
                "reduziert Wartungskosten",
                "erhöht die Effizienz",
                "verlängert die Lebensdauer",
                "minimiert Ausfallzeiten",
                "optimiert Ihre Prozesse",
                "senkt Betriebskosten",
                "steigert die Produktivität",
                "verbessert die Zuverlässigkeit"
            ],
            'call_to_actions': [
                "Bestellen Sie jetzt {product_name} und profitieren Sie von {benefit}!",
                "Überzeugen Sie sich selbst von der Qualität des {product_name}.",
                "Kontaktieren Sie uns für weitere Informationen zu {product_name}.",
                "Sichern Sie sich jetzt Ihr {product_name} zum besten Preis!",
                "Vertrauen Sie auf {product_name} für {application}."
            ],
            'adjectives': {
                'quality': ['hochwertig', 'erstklassig', 'premium', 'exzellent', 'superior'],
                'reliability': ['zuverlässig', 'robust', 'langlebig', 'beständig', 'stabil'],
                'innovation': ['innovativ', 'modern', 'fortschrittlich', 'zukunftsweisend'],
                'efficiency': ['effizient', 'leistungsstark', 'optimal', 'wirtschaftlich']
            }
        }
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process text generation task.
        
        Args:
            task: Task containing product data and keywords
            
        Returns:
            Generated text and metadata
        """
        try:
            self.status = AgentStatus.PROCESSING
            start_time = datetime.utcnow()
            
            # Validate task
            if not self.validate_task(task):
                raise ValueError("Invalid task configuration")
            
            # Extract task data
            product_data = task.get('product_data', {})
            keywords = task.get('keywords', {})
            template = task.get('template', self.template_type)
            
            # Generate text
            generated_text = await self._generate_product_description(
                product_data,
                keywords,
                template
            )
            
            # Optimize for SEO
            optimized_text = await self._optimize_for_seo(
                generated_text,
                keywords
            )
            
            # Calculate quality metrics
            quality_metrics = self._calculate_quality_metrics(
                optimized_text,
                keywords
            )
            
            # Generate meta description
            meta_description = self._generate_meta_description(
                product_data,
                keywords.get('main_keyword', '')
            )
            
            # Update statistics
            self.texts_generated += 1
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            self.status = AgentStatus.COMPLETED
            self.tasks_completed += 1
            
            return {
                'status': 'success',
                'generated_text': optimized_text,
                'meta_description': meta_description,
                'quality_metrics': quality_metrics,
                'keywords_used': self._extract_used_keywords(optimized_text, keywords),
                'word_count': len(optimized_text.split()),
                'processing_time': processing_time,
                'template_used': template,
                'seo_score': quality_metrics.get('seo_score', 0)
            }
            
        except Exception as e:
            logger.error(f"Text generation failed: {e}")
            self.status = AgentStatus.ERROR
            self.tasks_failed += 1
            
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """
        Validate text generation task.
        
        Args:
            task: Task to validate
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = ['product_data']
        
        for field in required_fields:
            if field not in task:
                logger.error(f"Missing required field: {field}")
                return False
        
        product_data = task.get('product_data', {})
        if not product_data.get('product_name') and not product_data.get('article_number'):
            logger.error("Product must have name or article number")
            return False
        
        return True
    
    async def _generate_product_description(
        self,
        product_data: Dict[str, Any],
        keywords: Dict[str, Any],
        template_type: str
    ) -> str:
        """
        Generate product description based on template.
        
        Args:
            product_data: Product information
            keywords: SEO keywords to integrate
            template_type: Type of template to use
            
        Returns:
            Generated product description
        """
        template = self.TEMPLATES.get(template_type, self.TEMPLATES['standard'])
        sections = []
        
        # Prepare data for text generation
        context = self._prepare_context(product_data, keywords)
        
        # Generate each section
        for section in template['structure']:
            section_text = await self._generate_section(section, context)
            if section_text:
                sections.append(section_text)
        
        # Combine sections
        full_text = ' '.join(sections)
        
        # Ensure text meets length requirements
        full_text = self._adjust_text_length(
            full_text,
            template['min_length'],
            template['max_length']
        )
        
        return full_text
    
    async def _generate_section(
        self,
        section_type: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Generate specific section of product description.
        
        Args:
            section_type: Type of section to generate
            context: Context data for generation
            
        Returns:
            Generated section text
        """
        if section_type == 'introduction':
            return self._generate_introduction(context)
        
        elif section_type == 'main_features':
            return self._generate_features(context)
        
        elif section_type == 'technical_details':
            return self._generate_technical_details(context)
        
        elif section_type == 'benefits':
            return self._generate_benefits(context)
        
        elif section_type == 'applications':
            return self._generate_applications(context)
        
        elif section_type == 'call_to_action':
            return self._generate_cta(context)
        
        else:
            return ""
    
    def _generate_introduction(self, context: Dict[str, Any]) -> str:
        """Generate introduction paragraph"""
        template = random.choice(self.text_components['introductions'])
        
        # Fill template with context data
        introduction = template.format(
            product_name=context.get('product_name', 'Produkt'),
            product_type=context.get('product_type', 'Produkt'),
            application=context.get('main_application', 'verschiedene Anwendungen'),
            adjective=random.choice(self.text_components['adjectives']['quality']),
            key_feature=context.get('key_feature', 'hervorragende Eigenschaften')
        )
        
        # Integrate main keyword naturally
        main_keyword = context.get('main_keyword', '')
        if main_keyword and main_keyword.lower() not in introduction.lower():
            introduction = self._integrate_keyword(introduction, main_keyword, 'start')
        
        return introduction
    
    def _generate_features(self, context: Dict[str, Any]) -> str:
        """Generate features section"""
        features = context.get('features', [])
        if not features:
            features = random.sample(self.text_components['feature_descriptions'], 3)
        
        feature_text = []
        transitions = self.text_components['transitions'].copy()
        random.shuffle(transitions)
        
        for i, feature in enumerate(features[:5]):  # Max 5 features
            if i == 0:
                feature_text.append(f"Das Produkt zeichnet sich durch {feature} aus.")
            else:
                transition = transitions[i % len(transitions)]
                feature_text.append(f"{transition} das Produkt {feature}.")
        
        # Integrate secondary keywords
        text = ' '.join(feature_text)
        for keyword in context.get('secondary_keywords', [])[:2]:
            if keyword.lower() not in text.lower():
                text = self._integrate_keyword(text, keyword, 'middle')
        
        return text
    
    def _generate_technical_details(self, context: Dict[str, Any]) -> str:
        """Generate technical details section"""
        if not self.include_technical or not context.get('specifications'):
            return ""
        
        specs = context.get('specifications', {})
        details = []
        
        details.append("Technische Spezifikationen:")
        
        for key, value in list(specs.items())[:5]:  # Max 5 specs
            details.append(f"• {key}: {value}")
        
        # Add technical keywords
        tech_text = ' '.join(details)
        tech_keywords = [k for k in context.get('long_tail_keywords', []) 
                        if any(term in k.lower() for term in ['mm', 'kg', 'kw', 'bar'])]
        
        for keyword in tech_keywords[:1]:
            tech_text = self._integrate_keyword(tech_text, keyword, 'end')
        
        return tech_text
    
    def _generate_benefits(self, context: Dict[str, Any]) -> str:
        """Generate benefits section"""
        benefits = context.get('benefits', 
                              random.sample(self.text_components['benefits'], 3))
        
        benefit_text = f"Mit {context.get('product_name', 'diesem Produkt')} "
        benefit_text += ', '.join(benefits[:3])
        benefit_text += '.'
        
        # Add value proposition
        if context.get('unique_selling_point'):
            benefit_text += f" {context['unique_selling_point']}"
        
        return benefit_text
    
    def _generate_applications(self, context: Dict[str, Any]) -> str:
        """Generate applications section"""
        applications = context.get('applications', [])
        
        if not applications:
            return ""
        
        app_text = "Ideal geeignet für: " + ', '.join(applications[:4])
        
        # Integrate long-tail keywords related to applications
        app_keywords = [k for k in context.get('long_tail_keywords', [])
                       if 'für' in k.lower() or 'anwendung' in k.lower()]
        
        for keyword in app_keywords[:1]:
            app_text = self._integrate_keyword(app_text, keyword, 'end')
        
        return app_text
    
    def _generate_cta(self, context: Dict[str, Any]) -> str:
        """Generate call-to-action"""
        template = random.choice(self.text_components['call_to_actions'])
        
        cta = template.format(
            product_name=context.get('product_name', 'dieses Produkt'),
            benefit=random.choice(self.text_components['benefits']),
            application=context.get('main_application', 'Ihre Anforderungen')
        )
        
        # Ensure main keyword appears in CTA
        main_keyword = context.get('main_keyword', '')
        if main_keyword and main_keyword.lower() not in cta.lower():
            cta = self._integrate_keyword(cta, main_keyword, 'natural')
        
        return cta
    
    def _prepare_context(
        self,
        product_data: Dict[str, Any],
        keywords: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Prepare context for text generation.
        
        Args:
            product_data: Product information
            keywords: SEO keywords
            
        Returns:
            Prepared context dictionary
        """
        context = {
            'product_name': product_data.get('article_designation', 
                                            product_data.get('article_number', 'Produkt')),
            'product_type': self._extract_product_type(product_data),
            'main_keyword': keywords.get('main_keyword', ''),
            'secondary_keywords': keywords.get('secondary_keywords', []),
            'long_tail_keywords': keywords.get('long_tail_keywords', []),
            'features': product_data.get('features', []),
            'specifications': product_data.get('specifications', {}),
            'benefits': product_data.get('benefits', []),
            'applications': product_data.get('applications', []),
            'manufacturer': product_data.get('manufacturer', ''),
            'article_group': product_data.get('article_group', ''),
            'unique_selling_point': product_data.get('usp', ''),
            'main_application': self._determine_main_application(product_data),
            'key_feature': self._extract_key_feature(product_data)
        }
        
        return context
    
    def _extract_product_type(self, product_data: Dict[str, Any]) -> str:
        """Extract product type from data"""
        article_group = product_data.get('article_group', '')
        
        if 'lager' in article_group.lower():
            return 'Lager'
        elif 'dichtung' in article_group.lower():
            return 'Dichtung'
        elif 'kupplung' in article_group.lower():
            return 'Kupplung'
        else:
            return 'Industriekomponente'
    
    def _determine_main_application(self, product_data: Dict[str, Any]) -> str:
        """Determine main application area"""
        applications = product_data.get('applications', [])
        
        if applications:
            return applications[0]
        
        # Default applications based on product type
        article_group = product_data.get('article_group', '').lower()
        
        if 'kugellager' in article_group:
            return 'rotierende Maschinenelemente'
        elif 'rollenlager' in article_group:
            return 'hochbelastete Anwendungen'
        elif 'nadellager' in article_group:
            return 'platzsparende Konstruktionen'
        else:
            return 'industrielle Anwendungen'
    
    def _extract_key_feature(self, product_data: Dict[str, Any]) -> str:
        """Extract key feature for highlighting"""
        features = product_data.get('features', [])
        
        if features:
            return features[0]
        
        # Generate based on product type
        if product_data.get('manufacturer') in ['SKF', 'FAG', 'INA']:
            return 'Premium-Qualität vom Markenhersteller'
        else:
            return 'bewährte Qualität'
    
    async def _optimize_for_seo(
        self,
        text: str,
        keywords: Dict[str, Any]
    ) -> str:
        """
        Optimize text for SEO.
        
        Args:
            text: Generated text
            keywords: Keywords to optimize for
            
        Returns:
            SEO-optimized text
        """
        # Check and adjust keyword density
        main_keyword = keywords.get('main_keyword', '')
        
        if main_keyword:
            current_density = self._calculate_keyword_density(text, main_keyword)
            
            if current_density < self.target_keyword_density:
                # Add more keyword occurrences
                text = self._increase_keyword_density(text, main_keyword)
            elif current_density > self.max_keyword_density:
                # Reduce keyword occurrences
                text = self._reduce_keyword_density(text, main_keyword)
        
        # Ensure keyword appears in first 100 words
        text = self._ensure_early_keyword_placement(text, main_keyword)
        
        # Optimize sentence structure
        text = self._optimize_sentence_structure(text)
        
        # Add semantic variations
        text = self._add_semantic_variations(text, keywords)
        
        return text
    
    def _integrate_keyword(
        self,
        text: str,
        keyword: str,
        position: str = 'natural'
    ) -> str:
        """
        Integrate keyword into text naturally.
        
        Args:
            text: Original text
            keyword: Keyword to integrate
            position: Where to place (start, middle, end, natural)
            
        Returns:
            Text with integrated keyword
        """
        if not keyword or keyword.lower() in text.lower():
            return text
        
        sentences = text.split('. ')
        
        if position == 'start' and len(sentences) > 0:
            # Add to first sentence
            sentences[0] = f"{sentences[0]} ({keyword})"
        
        elif position == 'middle' and len(sentences) > 2:
            # Add to middle sentence
            mid = len(sentences) // 2
            sentences[mid] = f"{sentences[mid]}, einschließlich {keyword},"
        
        elif position == 'end' and len(sentences) > 0:
            # Add to last sentence
            sentences[-1] = f"{sentences[-1]} - perfekt für {keyword}"
        
        else:
            # Natural integration - find best spot
            for i, sentence in enumerate(sentences):
                if len(sentence.split()) > 10:  # Long enough sentence
                    sentences[i] = f"{sentence}, speziell für {keyword} optimiert,"
                    break
        
        return '. '.join(sentences)
    
    def _calculate_keyword_density(self, text: str, keyword: str) -> float:
        """Calculate keyword density in text"""
        if not text or not keyword:
            return 0
        
        text_lower = text.lower()
        keyword_lower = keyword.lower()
        
        # Count keyword occurrences
        occurrences = text_lower.count(keyword_lower)
        
        # Calculate density
        total_words = len(text.split())
        keyword_words = len(keyword.split())
        
        if total_words == 0:
            return 0
        
        density = (occurrences * keyword_words) / total_words
        
        return density
    
    def _increase_keyword_density(self, text: str, keyword: str) -> str:
        """Increase keyword density to meet target"""
        current_density = self._calculate_keyword_density(text, keyword)
        target_occurrences = int((self.target_keyword_density * len(text.split())) 
                                 / len(keyword.split()))
        current_occurrences = text.lower().count(keyword.lower())
        
        needed = target_occurrences - current_occurrences
        
        if needed <= 0:
            return text
        
        # Add keyword variations naturally
        variations = [
            f"Mit {keyword}",
            f"Dank {keyword}",
            f"Durch {keyword}",
            f"Das {keyword}",
            keyword.capitalize()
        ]
        
        sentences = text.split('. ')
        
        for _ in range(min(needed, 3)):  # Max 3 additions
            if len(sentences) > 3:
                # Add to a random sentence
                idx = random.randint(1, len(sentences) - 2)
                variation = random.choice(variations)
                sentences[idx] = f"{sentences[idx]}. {variation} erreichen Sie optimale Ergebnisse"
        
        return '. '.join(sentences)
    
    def _reduce_keyword_density(self, text: str, keyword: str) -> str:
        """Reduce keyword density if too high"""
        # Replace some occurrences with pronouns or synonyms
        replacements = ['das Produkt', 'diese Lösung', 'es', 'die Komponente']
        
        # Count occurrences
        occurrences = text.lower().count(keyword.lower())
        target_occurrences = int((self.max_keyword_density * len(text.split())) 
                                 / len(keyword.split()))
        
        to_remove = occurrences - target_occurrences
        
        if to_remove <= 0:
            return text
        
        # Replace some keyword occurrences
        for _ in range(to_remove):
            replacement = random.choice(replacements)
            # Case-insensitive replacement of first occurrence
            pattern = re.compile(re.escape(keyword), re.IGNORECASE)
            text = pattern.sub(replacement, text, count=1)
        
        return text
    
    def _ensure_early_keyword_placement(self, text: str, keyword: str) -> str:
        """Ensure keyword appears in first 100 words"""
        if not keyword:
            return text
        
        first_100 = ' '.join(text.split()[:100])
        
        if keyword.lower() not in first_100.lower():
            # Add keyword to first sentence
            sentences = text.split('. ')
            if sentences:
                sentences[0] = f"{keyword} - {sentences[0]}"
                text = '. '.join(sentences)
        
        return text
    
    def _optimize_sentence_structure(self, text: str) -> str:
        """Optimize sentence structure for readability"""
        sentences = text.split('. ')
        optimized = []
        
        for sentence in sentences:
            words = sentence.split()
            
            # Break up very long sentences
            if len(words) > self.SEO_RULES['readability']['sentence_length_max']:
                # Find natural break point
                mid = len(words) // 2
                part1 = ' '.join(words[:mid])
                part2 = ' '.join(words[mid:])
                optimized.extend([part1, part2])
            else:
                optimized.append(sentence)
        
        return '. '.join(optimized)
    
    def _add_semantic_variations(
        self,
        text: str,
        keywords: Dict[str, Any]
    ) -> str:
        """Add semantic variations of keywords"""
        # This would integrate with a more sophisticated NLP system
        # For now, using simple synonyms
        
        main_keyword = keywords.get('main_keyword', '')
        
        if 'lager' in main_keyword.lower():
            variations = ['Wälzlager', 'Kugellager', 'Rollenlager']
        elif 'dichtung' in main_keyword.lower():
            variations = ['Abdichtung', 'Dichtungselement', 'Seal']
        else:
            return text
        
        # Add one variation if not present
        for variation in variations:
            if variation.lower() not in text.lower():
                text = self._integrate_keyword(text, variation, 'natural')
                break
        
        return text
    
    def _adjust_text_length(
        self,
        text: str,
        min_length: int,
        max_length: int
    ) -> str:
        """Adjust text to meet length requirements"""
        words = text.split()
        current_length = len(words)
        
        if current_length < min_length:
            # Add more content
            additional = self._generate_additional_content(min_length - current_length)
            text = f"{text} {additional}"
        
        elif current_length > max_length:
            # Trim text
            text = ' '.join(words[:max_length])
            # Ensure last sentence is complete
            last_period = text.rfind('.')
            if last_period > max_length * 0.8:  # Keep if we have most of the content
                text = text[:last_period + 1]
        
        return text
    
    def _generate_additional_content(self, words_needed: int) -> str:
        """Generate additional content to meet length requirements"""
        additional_phrases = [
            "Qualität und Zuverlässigkeit stehen bei uns an erster Stelle.",
            "Profitieren Sie von unserer langjährigen Erfahrung.",
            "Wir bieten Ihnen kompetente Beratung und schnelle Lieferung.",
            "Alle Produkte entsprechen höchsten Qualitätsstandards.",
            "Vertrauen Sie auf bewährte Technik für Ihre Anwendungen."
        ]
        
        content = []
        words_added = 0
        
        while words_added < words_needed and additional_phrases:
            phrase = random.choice(additional_phrases)
            additional_phrases.remove(phrase)
            content.append(phrase)
            words_added += len(phrase.split())
        
        return ' '.join(content)
    
    def _generate_meta_description(
        self,
        product_data: Dict[str, Any],
        main_keyword: str
    ) -> str:
        """
        Generate SEO meta description.
        
        Args:
            product_data: Product information
            main_keyword: Main SEO keyword
            
        Returns:
            Meta description (150-160 characters)
        """
        product_name = product_data.get('article_designation', 
                                       product_data.get('article_number', ''))
        
        templates = [
            f"{main_keyword} ➤ {product_name} zum besten Preis kaufen ✓ Schnelle Lieferung ✓ Top Qualität ✓ Jetzt bestellen!",
            f"Kaufen Sie {product_name} {main_keyword} ✓ Markenqualität ✓ Günstige Preise ✓ Große Auswahl ✓ Schneller Versand",
            f"{product_name} | {main_keyword} | Premium Qualität ✓ Sofort lieferbar ✓ Fachberatung ✓ Jetzt online kaufen!"
        ]
        
        meta = random.choice(templates)
        
        # Ensure length is within limits (150-160 chars)
        if len(meta) > 160:
            meta = meta[:157] + "..."
        elif len(meta) < 150:
            meta += " ✓ Bestellen Sie jetzt!"
        
        return meta
    
    def _calculate_quality_metrics(
        self,
        text: str,
        keywords: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate quality metrics for generated text.
        
        Args:
            text: Generated text
            keywords: Used keywords
            
        Returns:
            Quality metrics dictionary
        """
        metrics = {}
        
        # Word count
        words = text.split()
        metrics['word_count'] = len(words)
        
        # Sentence metrics
        sentences = text.split('. ')
        metrics['sentence_count'] = len(sentences)
        metrics['avg_sentence_length'] = len(words) / max(len(sentences), 1)
        
        # Keyword metrics
        main_keyword = keywords.get('main_keyword', '')
        if main_keyword:
            metrics['keyword_density'] = self._calculate_keyword_density(text, main_keyword)
            metrics['keyword_in_first_100'] = main_keyword.lower() in ' '.join(words[:100]).lower()
        
        # Readability score (simplified)
        metrics['readability_score'] = self._calculate_readability_score(text)
        
        # SEO score
        metrics['seo_score'] = self._calculate_seo_score(metrics)
        
        # Uniqueness indicators
        metrics['unique_phrases'] = len(set(sentences))
        metrics['vocabulary_richness'] = len(set(words)) / len(words)
        
        return metrics
    
    def _calculate_readability_score(self, text: str) -> float:
        """Calculate simplified readability score"""
        words = text.split()
        sentences = text.split('. ')
        
        if not sentences:
            return 0
        
        avg_sentence_length = len(words) / len(sentences)
        
        # Simple scoring based on sentence length
        if avg_sentence_length <= 20:
            base_score = 90
        elif avg_sentence_length <= 25:
            base_score = 70
        else:
            base_score = 50
        
        # Adjust for paragraph structure
        if '\n\n' in text:
            base_score += 5
        
        return min(base_score, 100)
    
    def _calculate_seo_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall SEO score"""
        score = 0
        max_score = 100
        
        # Word count (20 points)
        word_count = metrics.get('word_count', 0)
        if 150 <= word_count <= 500:
            score += 20
        elif 100 <= word_count <= 600:
            score += 10
        
        # Keyword density (30 points)
        density = metrics.get('keyword_density', 0)
        if 0.015 <= density <= 0.03:
            score += 30
        elif 0.01 <= density <= 0.04:
            score += 15
        
        # Keyword placement (20 points)
        if metrics.get('keyword_in_first_100', False):
            score += 20
        
        # Readability (20 points)
        readability = metrics.get('readability_score', 0)
        score += (readability / 100) * 20
        
        # Vocabulary richness (10 points)
        richness = metrics.get('vocabulary_richness', 0)
        if richness >= 0.5:
            score += 10
        elif richness >= 0.3:
            score += 5
        
        return min(score, max_score)
    
    def _extract_used_keywords(
        self,
        text: str,
        keywords: Dict[str, Any]
    ) -> List[str]:
        """Extract which keywords were actually used in text"""
        used = []
        text_lower = text.lower()
        
        # Check main keyword
        main = keywords.get('main_keyword', '')
        if main and main.lower() in text_lower:
            used.append(main)
        
        # Check secondary keywords
        for keyword in keywords.get('secondary_keywords', []):
            if keyword.lower() in text_lower:
                used.append(keyword)
        
        # Check long-tail keywords
        for keyword in keywords.get('long_tail_keywords', []):
            if keyword.lower() in text_lower:
                used.append(keyword)
        
        return used
    
    def get_settings(self) -> Dict[str, Any]:
        """Get agent settings"""
        return {
            'language': self.language,
            'template_type': self.template_type,
            'min_description_length': self.min_length,
            'max_description_length': self.max_length,
            'seo_keyword_density': self.target_keyword_density,
            'max_keyword_density': self.max_keyword_density,
            'keyword_placement_strategy': self.keyword_strategy,
            'include_technical_details': self.include_technical
        }