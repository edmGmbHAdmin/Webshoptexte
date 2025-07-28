"""
Data Models for Google Keyword Planner Integration

This module defines the data structures used for storing and processing
keyword research data from the Google Ads API.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional, Any
from enum import Enum


class CompetitionLevel(Enum):
    """Keyword competition levels."""
    UNSPECIFIED = "UNSPECIFIED"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class KeywordMatchType(Enum):
    """Keyword match types for Google Ads."""
    BROAD = "BROAD"
    PHRASE = "PHRASE"
    EXACT = "EXACT"


class TargetingLocation(Enum):
    """Predefined targeting locations for German-speaking markets."""
    GERMANY = "2276"
    AUSTRIA = "2040"
    SWITZERLAND = "2756"
    LIECHTENSTEIN = "2438"


@dataclass
class MonthlySearchVolume:
    """Monthly search volume data for a specific month."""
    year: int
    month: int
    monthly_searches: int
    
    @property
    def date_string(self) -> str:
        """Return formatted date string."""
        return f"{self.year}-{self.month:02d}"
    
    @property
    def quarter(self) -> int:
        """Return quarter number (1-4)."""
        return (self.month - 1) // 3 + 1


@dataclass
class KeywordMetrics:
    """
    Comprehensive metrics for a keyword from Google Ads API.
    
    Attributes:
        avg_monthly_searches: Average monthly search volume
        monthly_search_volumes: List of monthly search volumes
        competition: Competition level enum
        competition_index: Competition index (0-100)
        low_top_of_page_bid_micros: Low range CPC bid in micros
        high_top_of_page_bid_micros: High range CPC bid in micros
    """
    avg_monthly_searches: int
    monthly_search_volumes: List[Dict[str, Any]] = field(default_factory=list)
    competition: CompetitionLevel = CompetitionLevel.UNSPECIFIED
    competition_index: int = 0
    low_top_of_page_bid_micros: int = 0
    high_top_of_page_bid_micros: int = 0
    
    @property
    def low_cpc_euros(self) -> float:
        """Get low CPC in Euros."""
        return self.low_top_of_page_bid_micros / 1_000_000
    
    @property
    def high_cpc_euros(self) -> float:
        """Get high CPC in Euros."""
        return self.high_top_of_page_bid_micros / 1_000_000
    
    @property
    def avg_cpc_euros(self) -> float:
        """Get average CPC in Euros."""
        return (self.low_cpc_euros + self.high_cpc_euros) / 2
    
    def get_seasonal_trend(self) -> str:
        """
        Analyze seasonal trend from monthly data.
        
        Returns:
            String describing trend: 'increasing', 'decreasing', 'stable', 'seasonal'
        """
        if not self.monthly_search_volumes or len(self.monthly_search_volumes) < 6:
            return "insufficient_data"
        
        # Extract search volumes
        volumes = [v.get('monthly_searches', 0) for v in self.monthly_search_volumes]
        
        # Calculate trend
        first_half_avg = sum(volumes[:6]) / 6
        second_half_avg = sum(volumes[-6:]) / 6
        
        if second_half_avg > first_half_avg * 1.2:
            return "increasing"
        elif second_half_avg < first_half_avg * 0.8:
            return "decreasing"
        
        # Check for seasonal patterns
        max_volume = max(volumes)
        min_volume = min(volumes)
        
        if max_volume > min_volume * 2:
            return "seasonal"
        
        return "stable"


@dataclass
class KeywordIdea:
    """
    Represents a keyword suggestion from Google Keyword Planner.
    
    Attributes:
        keyword_text: The actual keyword text
        metrics: KeywordMetrics object with all metrics
        relevance_score: Calculated relevance score (0-100)
        language: Language of the keyword
        location: Target location
        timestamp: When this data was fetched
    """
    keyword_text: str
    metrics: KeywordMetrics
    relevance_score: float = 0.0
    language: str = "de"
    location: str = "Germany"
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def word_count(self) -> int:
        """Get number of words in keyword."""
        return len(self.keyword_text.split())
    
    @property
    def is_long_tail(self) -> bool:
        """Check if keyword is long-tail (4+ words)."""
        return self.word_count >= 4
    
    @property
    def is_question(self) -> bool:
        """Check if keyword is a question."""
        question_words = {'was', 'wie', 'warum', 'wann', 'wo', 'wer', 'welche', 'welcher', 'welches'}
        first_word = self.keyword_text.lower().split()[0] if self.keyword_text else ""
        return first_word in question_words
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'keyword_text': self.keyword_text,
            'avg_monthly_searches': self.metrics.avg_monthly_searches,
            'competition': self.metrics.competition.value,
            'competition_index': self.metrics.competition_index,
            'low_cpc_euros': self.metrics.low_cpc_euros,
            'high_cpc_euros': self.metrics.high_cpc_euros,
            'relevance_score': self.relevance_score,
            'word_count': self.word_count,
            'is_long_tail': self.is_long_tail,
            'is_question': self.is_question,
            'language': self.language,
            'location': self.location,
            'timestamp': self.timestamp.isoformat()
        }


@dataclass
class SearchVolumeData:
    """
    Search volume data for a specific keyword.
    
    Used for storing historical search volume information.
    """
    avg_monthly_searches: int
    monthly_search_volumes: List[Dict[str, Any]] = field(default_factory=list)
    competition: CompetitionLevel = CompetitionLevel.UNSPECIFIED
    competition_index: int = 0
    low_top_of_page_bid_micros: int = 0
    high_top_of_page_bid_micros: int = 0
    last_updated: datetime = field(default_factory=datetime.now)
    
    def is_stale(self, days: int = 30) -> bool:
        """Check if data is older than specified days."""
        age = datetime.now() - self.last_updated
        return age.days > days


@dataclass
class KeywordPlan:
    """
    Represents a keyword plan for organizing keyword research.
    
    Attributes:
        name: Plan name
        keywords: List of keywords in the plan
        forecast_metrics: Forecast data if available
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """
    name: str
    keywords: List[KeywordIdea] = field(default_factory=list)
    forecast_metrics: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def add_keyword(self, keyword: KeywordIdea):
        """Add a keyword to the plan."""
        self.keywords.append(keyword)
        self.updated_at = datetime.now()
    
    def remove_keyword(self, keyword_text: str):
        """Remove a keyword from the plan."""
        self.keywords = [k for k in self.keywords if k.keyword_text != keyword_text]
        self.updated_at = datetime.now()
    
    def get_total_search_volume(self) -> int:
        """Get total search volume for all keywords."""
        return sum(k.metrics.avg_monthly_searches for k in self.keywords)
    
    def get_keywords_by_competition(self, level: CompetitionLevel) -> List[KeywordIdea]:
        """Get keywords filtered by competition level."""
        return [k for k in self.keywords if k.metrics.competition == level]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'name': self.name,
            'keywords': [k.to_dict() for k in self.keywords],
            'total_keywords': len(self.keywords),
            'total_search_volume': self.get_total_search_volume(),
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


@dataclass
class KeywordResearchSession:
    """
    Represents a complete keyword research session with metadata.
    
    Attributes:
        session_id: Unique session identifier
        project_name: Name of the project/product
        seed_keywords: Initial seed keywords used
        seed_urls: Seed URLs used
        generated_keywords: All generated keyword ideas
        selected_keywords: Keywords selected for use
        filters_applied: Filters used during research
        started_at: Session start time
        completed_at: Session completion time
    """
    session_id: str
    project_name: str
    seed_keywords: List[str] = field(default_factory=list)
    seed_urls: List[str] = field(default_factory=list)
    generated_keywords: List[KeywordIdea] = field(default_factory=list)
    selected_keywords: List[KeywordIdea] = field(default_factory=list)
    filters_applied: Dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    def add_generated_keyword(self, keyword: KeywordIdea):
        """Add a generated keyword to the session."""
        self.generated_keywords.append(keyword)
    
    def select_keyword(self, keyword: KeywordIdea):
        """Mark a keyword as selected."""
        if keyword not in self.selected_keywords:
            self.selected_keywords.append(keyword)
    
    def complete_session(self):
        """Mark session as completed."""
        self.completed_at = datetime.now()
    
    @property
    def duration_minutes(self) -> Optional[int]:
        """Get session duration in minutes."""
        if self.completed_at:
            duration = self.completed_at - self.started_at
            return int(duration.total_seconds() / 60)
        return None
    
    @property
    def selection_rate(self) -> float:
        """Get percentage of keywords selected."""
        if not self.generated_keywords:
            return 0.0
        return len(self.selected_keywords) / len(self.generated_keywords) * 100
    
    def get_summary(self) -> Dict[str, Any]:
        """Get session summary."""
        return {
            'session_id': self.session_id,
            'project_name': self.project_name,
            'seed_keywords_count': len(self.seed_keywords),
            'seed_urls_count': len(self.seed_urls),
            'generated_keywords_count': len(self.generated_keywords),
            'selected_keywords_count': len(self.selected_keywords),
            'selection_rate': f"{self.selection_rate:.1f}%",
            'duration_minutes': self.duration_minutes,
            'filters_applied': self.filters_applied,
            'started_at': self.started_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


@dataclass
class GermanMarketConfig:
    """
    Configuration specific to German market keyword research.
    
    Attributes:
        include_austria: Include Austrian market
        include_switzerland: Include Swiss market
        include_umlauts: Process umlaut variations
        compound_word_analysis: Analyze German compound words
        regional_variations: Include regional variations
    """
    include_austria: bool = True
    include_switzerland: bool = True
    include_umlauts: bool = True
    compound_word_analysis: bool = True
    regional_variations: bool = False
    
    def get_location_ids(self) -> List[str]:
        """Get list of location IDs based on configuration."""
        locations = [TargetingLocation.GERMANY.value]
        
        if self.include_austria:
            locations.append(TargetingLocation.AUSTRIA.value)
        
        if self.include_switzerland:
            locations.append(TargetingLocation.SWITZERLAND.value)
        
        return locations
    
    def get_language_variations(self) -> List[str]:
        """Get language variations to consider."""
        variations = ["de"]  # Standard German
        
        if self.include_austria:
            variations.append("de-AT")  # Austrian German
        
        if self.include_switzerland:
            variations.append("de-CH")  # Swiss German
        
        return variations