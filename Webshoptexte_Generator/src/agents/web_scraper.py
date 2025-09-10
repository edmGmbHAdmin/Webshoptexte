"""
Modul: Web Scraper Agent
Beschreibung: Umfassender Web-Scraping-Agent für das Sammeln von Produktinformationen von Herstellerwebsites
Autor: Web Scraper Agent
Datum: 2025-01-28
Version: 1.0.0
"""

import asyncio
import aiohttp
import json
import re
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Union, Tuple
from dataclasses import dataclass, asdict
from urllib.parse import urljoin, urlparse
import logging
import hashlib
from pathlib import Path

# Third-party imports
import yaml
from bs4 import BeautifulSoup, Tag
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException

# Local imports
from ..core.agent_base import BaseAgent, AgentStatus


# Data structures
@dataclass
class ScrapedProduct:
    """Datenklasse für gescrapte Produktdaten"""
    article_number: str
    manufacturer: str
    name: Optional[str] = None
    description: Optional[str] = None
    specifications: Dict[str, Any] = None
    images: List[str] = None
    documents: List[str] = None
    category: Optional[str] = None
    technical_data: Dict[str, Any] = None
    dimensions: Dict[str, float] = None
    load_ratings: Dict[str, float] = None
    speed_ratings: Dict[str, int] = None
    source_url: Optional[str] = None
    scraped_at: datetime = None
    quality_score: float = 0.0
    
    def __post_init__(self):
        if self.specifications is None:
            self.specifications = {}
        if self.images is None:
            self.images = []
        if self.documents is None:
            self.documents = []
        if self.technical_data is None:
            self.technical_data = {}
        if self.dimensions is None:
            self.dimensions = {}
        if self.load_ratings is None:
            self.load_ratings = {}
        if self.speed_ratings is None:
            self.speed_ratings = {}
        if self.scraped_at is None:
            self.scraped_at = datetime.utcnow()


@dataclass
class ScrapeRequest:
    """Scrape-Request Datenstruktur"""
    article_number: str
    manufacturer: str
    product_name: Optional[str] = None
    priority: int = 0
    timeout: int = 30
    use_selenium: bool = False
    custom_selectors: Optional[Dict[str, str]] = None


@dataclass
class ScrapeResult:
    """Scrape-Ergebnis Datenstruktur"""
    success: bool
    data: Optional[ScrapedProduct]
    error: Optional[str] = None
    processing_time: float = 0.0
    retry_count: int = 0
    cache_hit: bool = False


class RateLimiter:
    """Rate Limiter für Scraping-Anfragen"""
    
    def __init__(self, requests_per_second: float = 0.5, burst_size: int = 1):
        self.requests_per_second = requests_per_second
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_refill = time.time()
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> None:
        """Wartet bis ein Token verfügbar ist"""
        async with self._lock:
            now = time.time()
            # Refill tokens
            elapsed = now - self.last_refill
            self.tokens = min(
                self.burst_size, 
                self.tokens + elapsed * self.requests_per_second
            )
            self.last_refill = now
            
            if self.tokens >= 1:
                self.tokens -= 1
                return
            
            # Wait for next token
            wait_time = (1 - self.tokens) / self.requests_per_second
            await asyncio.sleep(wait_time)
            self.tokens = 0


class ScrapingCache:
    """Cache für gescrapte Daten"""
    
    def __init__(self, cache_duration_hours: int = 24):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.cache_duration = timedelta(hours=cache_duration_hours)
    
    def _generate_key(self, article_number: str, manufacturer: str) -> str:
        """Generiert Cache-Schlüssel"""
        return hashlib.md5(f"{manufacturer}:{article_number}".encode()).hexdigest()
    
    def get(self, article_number: str, manufacturer: str) -> Optional[ScrapedProduct]:
        """Ruft Daten aus dem Cache ab"""
        key = self._generate_key(article_number, manufacturer)
        
        if key in self.cache:
            entry = self.cache[key]
            if datetime.utcnow() - entry['timestamp'] < self.cache_duration:
                return ScrapedProduct(**entry['data'])
            else:
                del self.cache[key]
        
        return None
    
    def set(self, article_number: str, manufacturer: str, data: ScrapedProduct) -> None:
        """Speichert Daten im Cache"""
        key = self._generate_key(article_number, manufacturer)
        self.cache[key] = {
            'data': asdict(data),
            'timestamp': datetime.utcnow()
        }
    
    def clear_expired(self) -> None:
        """Entfernt abgelaufene Cache-Einträge"""
        now = datetime.utcnow()
        expired_keys = [
            key for key, entry in self.cache.items()
            if now - entry['timestamp'] >= self.cache_duration
        ]
        for key in expired_keys:
            del self.cache[key]


class ManufacturerParser:
    """Hersteller-spezifische Parser-Klasse"""
    
    def __init__(self, manufacturer_config: Dict[str, Any]):
        self.config = manufacturer_config
        self.name = manufacturer_config.get('name', '')
        self.base_url = manufacturer_config.get('base_url', '')
        self.selectors = manufacturer_config.get('selectors', {})
        self.search_pattern = manufacturer_config.get('search_pattern', '')
    
    def build_product_url(self, article_number: str) -> str:
        """Erstellt Produkt-URL basierend auf Artikelnummer"""
        if not self.search_pattern:
            return ""
        
        # Replace placeholder with actual article number
        url_path = self.search_pattern.format(article_number=article_number)
        return urljoin(self.base_url, url_path)
    
    def parse_product_data(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extrahiert Produktdaten aus der HTML-Struktur"""
        data = {}
        
        try:
            # Extract product name
            if 'product_name' in self.selectors:
                name_element = soup.select_one(self.selectors['product_name'])
                if name_element:
                    data['name'] = name_element.get_text(strip=True)
            
            # Extract description
            if 'description' in self.selectors:
                desc_element = soup.select_one(self.selectors['description'])
                if desc_element:
                    data['description'] = desc_element.get_text(strip=True)
            
            # Extract specifications
            if 'specifications' in self.selectors:
                spec_elements = soup.select(self.selectors['specifications'])
                specifications = {}
                for element in spec_elements:
                    if element.name == 'table':
                        specs = self._parse_specification_table(element)
                        specifications.update(specs)
                data['specifications'] = specifications
            
            # Extract images
            if 'images' in self.selectors:
                img_elements = soup.select(self.selectors['images'])
                images = []
                for img in img_elements:
                    src = img.get('src') or img.get('data-src')
                    if src:
                        full_url = urljoin(url, src)
                        images.append(full_url)
                data['images'] = images
            
            # Extract documents
            if 'documents' in self.selectors:
                doc_elements = soup.select(self.selectors['documents'])
                documents = []
                for doc in doc_elements:
                    href = doc.get('href')
                    if href:
                        full_url = urljoin(url, href)
                        documents.append(full_url)
                data['documents'] = documents
            
        except Exception as e:
            logging.error(f"Error parsing product data for {self.name}: {str(e)}")
        
        return data
    
    def _parse_specification_table(self, table: Tag) -> Dict[str, str]:
        """Extrahiert Daten aus einer Spezifikationstabelle"""
        specs = {}
        
        try:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key and value:
                        specs[key] = value
        except Exception as e:
            logging.error(f"Error parsing specification table: {str(e)}")
        
        return specs


class WebScraperAgent(BaseAgent):
    """
    Web Scraper Agent für das automatisierte Sammeln von Produktinformationen
    von Herstellerwebsites mit erweiterten Scraping-Capabilities.
    """
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        """
        Initialisiert den Web Scraper Agent.
        
        Args:
            agent_id: Eindeutige Agent-ID
            config: Agent-Konfiguration
        """
        super().__init__(agent_id, "Web Scraper Agent", config)
        
        # Load scraper configuration
        self.scraper_config = self._load_scraper_config()
        
        # Initialize components
        self.rate_limiter = RateLimiter(
            requests_per_second=self.scraper_config.get('scraping', {}).get('rate_limiting', {}).get('requests_per_second', 0.5),
            burst_size=self.scraper_config.get('scraping', {}).get('rate_limiting', {}).get('burst_size', 1)
        )
        
        self.cache = ScrapingCache(
            cache_duration_hours=config.get('cache_duration_hours', 24)
        )
        
        # Initialize manufacturer parsers
        self.manufacturers: Dict[str, ManufacturerParser] = {}
        self._initialize_manufacturer_parsers()
        
        # Initialize extraction patterns
        self.extraction_patterns = self.scraper_config.get('extraction_patterns', {})
        
        # Session management
        self.session: Optional[aiohttp.ClientSession] = None
        self.selenium_driver: Optional[webdriver.Chrome] = None
        
        # Statistics
        self.scraping_stats = {
            'total_requests': 0,
            'successful_scrapes': 0,
            'failed_scrapes': 0,
            'cache_hits': 0,
            'average_response_time': 0.0
        }
        
        self.logger.info(f"Web Scraper Agent initialized with {len(self.manufacturers)} manufacturer parsers")
    
    def _load_scraper_config(self) -> Dict[str, Any]:
        """Lädt die Scraper-Konfiguration"""
        config_path = Path(__file__).parent.parent.parent / "config" / "scraper_config.yaml"
        
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            self.logger.error(f"Scraper config file not found: {config_path}")
            return {}
        except Exception as e:
            self.logger.error(f"Error loading scraper config: {str(e)}")
            return {}
    
    def _initialize_manufacturer_parsers(self) -> None:
        """Initialisiert die Hersteller-Parser"""
        manufacturers_config = self.scraper_config.get('manufacturers', {})
        
        for manufacturer_key, manufacturer_config in manufacturers_config.items():
            self.manufacturers[manufacturer_key.lower()] = ManufacturerParser(manufacturer_config)
            self.logger.debug(f"Initialized parser for manufacturer: {manufacturer_key}")
    
    async def _initialize_session(self) -> None:
        """Initialisiert die HTTP-Session"""
        if self.session is None or self.session.closed:
            headers = self.scraper_config.get('scraping', {}).get('headers', {})
            timeout_config = self.scraper_config.get('scraping', {}).get('timeouts', {})
            
            timeout = aiohttp.ClientTimeout(
                connect=timeout_config.get('connection', 10),
                total=timeout_config.get('read', 30)
            )
            
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=timeout
            )
    
    def _initialize_selenium_driver(self) -> webdriver.Chrome:
        """Initialisiert den Selenium WebDriver"""
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Set user agent
        headers = self.scraper_config.get('scraping', {}).get('headers', {})
        if 'User-Agent' in headers:
            options.add_argument(f'--user-agent={headers["User-Agent"]}')
        
        driver = webdriver.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verarbeitet eine Scraping-Aufgabe.
        
        Args:
            task: Task-Dictionary mit Scraping-Anforderungen
            
        Returns:
            Result-Dictionary mit gescrapten Daten
            
        Raises:
            ValueError: Bei ungültigen Task-Parametern
            Exception: Bei Scraping-Fehlern
        """
        start_time = time.time()
        
        try:
            # Validate and extract task parameters
            article_number = task.get('article_number')
            manufacturer = task.get('manufacturer', '').lower()
            
            if not article_number or not manufacturer:
                raise ValueError("article_number and manufacturer are required")
            
            # Create scrape request
            scrape_request = ScrapeRequest(
                article_number=article_number,
                manufacturer=manufacturer,
                product_name=task.get('product_name'),
                priority=task.get('priority', 0),
                timeout=task.get('timeout', 30),
                use_selenium=task.get('use_selenium', False),
                custom_selectors=task.get('custom_selectors')
            )
            
            # Check cache first
            cached_data = self.cache.get(article_number, manufacturer)
            if cached_data:
                self.scraping_stats['cache_hits'] += 1
                self.logger.info(f"Cache hit for {manufacturer}:{article_number}")
                
                return {
                    'success': True,
                    'data': asdict(cached_data),
                    'cache_hit': True,
                    'processing_time': time.time() - start_time
                }
            
            # Perform scraping
            if scrape_request.use_selenium or self._requires_selenium(manufacturer):
                result = await self._scrape_with_selenium(scrape_request)
            else:
                result = await self._scrape_with_aiohttp(scrape_request)
            
            # Update statistics
            self.scraping_stats['total_requests'] += 1
            if result.success:
                self.scraping_stats['successful_scrapes'] += 1
                # Cache successful results
                if result.data:
                    self.cache.set(article_number, manufacturer, result.data)
            else:
                self.scraping_stats['failed_scrapes'] += 1
            
            # Update average response time
            processing_time = time.time() - start_time
            total_successful = self.scraping_stats['successful_scrapes']
            if total_successful > 0:
                current_avg = self.scraping_stats['average_response_time']
                self.scraping_stats['average_response_time'] = (
                    (current_avg * (total_successful - 1) + processing_time) / total_successful
                )
            
            return {
                'success': result.success,
                'data': asdict(result.data) if result.data else None,
                'error': result.error,
                'processing_time': processing_time,
                'retry_count': result.retry_count,
                'cache_hit': result.cache_hit
            }
            
        except Exception as e:
            self.logger.error(f"Error processing scraping task: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def _requires_selenium(self, manufacturer: str) -> bool:
        """Prüft ob Selenium für einen Hersteller erforderlich ist"""
        # Add manufacturer-specific logic here
        javascript_heavy_sites = ['schaeffler', 'timken']
        return manufacturer in javascript_heavy_sites
    
    async def _scrape_with_aiohttp(self, request: ScrapeRequest) -> ScrapeResult:
        """
        Scraping mit aiohttp für statische Inhalte.
        
        Args:
            request: Scrape-Request
            
        Returns:
            ScrapeResult mit den Ergebnissen
        """
        start_time = time.time()
        retry_count = 0
        max_retries = self.scraper_config.get('scraping', {}).get('retry', {}).get('max_attempts', 3)
        
        while retry_count <= max_retries:
            try:
                # Rate limiting
                await self.rate_limiter.acquire()
                
                # Get manufacturer parser
                parser = self.manufacturers.get(request.manufacturer)
                if not parser:
                    return ScrapeResult(
                        success=False,
                        data=None,
                        error=f"No parser available for manufacturer: {request.manufacturer}"
                    )
                
                # Build URL
                url = parser.build_product_url(request.article_number)
                if not url:
                    return ScrapeResult(
                        success=False,
                        data=None,
                        error=f"Could not build URL for {request.manufacturer}:{request.article_number}"
                    )
                
                # Initialize session
                await self._initialize_session()
                
                # Make request
                self.logger.info(f"Scraping {url}")
                async with self.session.get(url) as response:
                    if response.status == 200:
                        content = await response.text()
                        soup = BeautifulSoup(content, 'lxml')
                        
                        # Parse product data
                        parsed_data = parser.parse_product_data(soup, url)
                        
                        # Create product object
                        product = ScrapedProduct(
                            article_number=request.article_number,
                            manufacturer=request.manufacturer,
                            source_url=url,
                            **parsed_data
                        )
                        
                        # Extract additional data using patterns
                        self._extract_technical_data(product, content)
                        
                        # Calculate quality score
                        product.quality_score = self._calculate_quality_score(product)
                        
                        return ScrapeResult(
                            success=True,
                            data=product,
                            processing_time=time.time() - start_time,
                            retry_count=retry_count
                        )
                    
                    elif response.status in self.scraper_config.get('scraping', {}).get('retry', {}).get('retry_on_status', []):
                        retry_count += 1
                        if retry_count <= max_retries:
                            backoff_factor = self.scraper_config.get('scraping', {}).get('retry', {}).get('backoff_factor', 2)
                            wait_time = backoff_factor ** retry_count
                            self.logger.warning(f"HTTP {response.status}, retrying in {wait_time}s (attempt {retry_count})")
                            await asyncio.sleep(wait_time)
                            continue
                    
                    return ScrapeResult(
                        success=False,
                        data=None,
                        error=f"HTTP {response.status}: {response.reason}",
                        retry_count=retry_count
                    )
                    
            except Exception as e:
                retry_count += 1
                if retry_count <= max_retries:
                    backoff_factor = self.scraper_config.get('scraping', {}).get('retry', {}).get('backoff_factor', 2)
                    wait_time = backoff_factor ** retry_count
                    self.logger.warning(f"Error occurred, retrying in {wait_time}s (attempt {retry_count}): {str(e)}")
                    await asyncio.sleep(wait_time)
                    continue
                
                return ScrapeResult(
                    success=False,
                    data=None,
                    error=str(e),
                    retry_count=retry_count
                )
        
        return ScrapeResult(
            success=False,
            data=None,
            error=f"Max retries ({max_retries}) exceeded",
            retry_count=retry_count
        )
    
    async def _scrape_with_selenium(self, request: ScrapeRequest) -> ScrapeResult:
        """
        Scraping mit Selenium für JavaScript-intensive Seiten.
        
        Args:
            request: Scrape-Request
            
        Returns:
            ScrapeResult mit den Ergebnissen
        """
        start_time = time.time()
        driver = None
        
        try:
            # Rate limiting
            await self.rate_limiter.acquire()
            
            # Get manufacturer parser
            parser = self.manufacturers.get(request.manufacturer)
            if not parser:
                return ScrapeResult(
                    success=False,
                    data=None,
                    error=f"No parser available for manufacturer: {request.manufacturer}"
                )
            
            # Build URL
            url = parser.build_product_url(request.article_number)
            if not url:
                return ScrapeResult(
                    success=False,
                    data=None,
                    error=f"Could not build URL for {request.manufacturer}:{request.article_number}"
                )
            
            # Initialize driver
            driver = self._initialize_selenium_driver()
            
            # Load page
            self.logger.info(f"Loading page with Selenium: {url}")
            driver.get(url)
            
            # Wait for content to load
            wait = WebDriverWait(driver, request.timeout)
            
            # Wait for specific elements based on manufacturer
            main_selector = parser.selectors.get('product_name') or 'h1'
            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, main_selector)))
            except TimeoutException:
                self.logger.warning(f"Timeout waiting for main content selector: {main_selector}")
            
            # Get page source and parse
            content = driver.page_source
            soup = BeautifulSoup(content, 'lxml')
            
            # Parse product data
            parsed_data = parser.parse_product_data(soup, url)
            
            # Create product object
            product = ScrapedProduct(
                article_number=request.article_number,
                manufacturer=request.manufacturer,
                source_url=url,
                **parsed_data
            )
            
            # Extract additional data using patterns
            self._extract_technical_data(product, content)
            
            # Calculate quality score
            product.quality_score = self._calculate_quality_score(product)
            
            return ScrapeResult(
                success=True,
                data=product,
                processing_time=time.time() - start_time
            )
            
        except Exception as e:
            self.logger.error(f"Error in Selenium scraping: {str(e)}")
            return ScrapeResult(
                success=False,
                data=None,
                error=str(e),
                processing_time=time.time() - start_time
            )
        
        finally:
            if driver:
                driver.quit()
    
    def _extract_technical_data(self, product: ScrapedProduct, content: str) -> None:
        """
        Extrahiert technische Daten mit Regex-Patterns.
        
        Args:
            product: Produkt-Objekt zum Anreichern
            content: HTML-Inhalt zum Durchsuchen
        """
        try:
            # Extract dimensions
            if 'dimensions' in self.extraction_patterns:
                for pattern_config in self.extraction_patterns['dimensions']:
                    pattern = pattern_config['pattern']
                    fields = pattern_config['fields']
                    
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        for i, field in enumerate(fields):
                            if i + 1 <= len(match.groups()):
                                try:
                                    value = float(match.group(i + 1))
                                    product.dimensions[field] = value
                                except (ValueError, IndexError):
                                    continue
            
            # Extract load ratings
            if 'load_ratings' in self.extraction_patterns:
                for pattern_config in self.extraction_patterns['load_ratings']:
                    pattern = pattern_config['pattern']
                    fields = pattern_config['fields']
                    
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        for i, field in enumerate(fields):
                            if i + 1 <= len(match.groups()):
                                try:
                                    value = float(match.group(i + 1))
                                    product.load_ratings[field] = value
                                except (ValueError, IndexError):
                                    continue
            
            # Extract speed ratings
            if 'speed_ratings' in self.extraction_patterns:
                for pattern_config in self.extraction_patterns['speed_ratings']:
                    pattern = pattern_config['pattern']
                    fields = pattern_config['fields']
                    
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        for i, field in enumerate(fields):
                            if i + 1 <= len(match.groups()):
                                try:
                                    value = int(match.group(i + 1))
                                    product.speed_ratings[field] = value
                                except (ValueError, IndexError):
                                    continue
            
        except Exception as e:
            self.logger.error(f"Error extracting technical data: {str(e)}")
    
    def _calculate_quality_score(self, product: ScrapedProduct) -> float:
        """
        Berechnet einen Qualitätsscore für gescrapte Daten.
        
        Args:
            product: Produkt-Objekt
            
        Returns:
            Quality-Score zwischen 0.0 und 100.0
        """
        score = 0.0
        max_score = 100.0
        
        # Basic data availability (40 points)
        if product.name:
            score += 15
        if product.description:
            score += 15
        if product.specifications:
            score += 10
        
        # Rich data availability (30 points)
        if product.images:
            score += 10
        if product.documents:
            score += 10
        if product.dimensions:
            score += 5
        if product.load_ratings:
            score += 5
        
        # Technical data completeness (20 points)
        if product.technical_data:
            score += 10
        if product.speed_ratings:
            score += 5
        if product.category:
            score += 5
        
        # Data quality (10 points)
        if product.description and len(product.description) > 50:
            score += 5
        if len(product.specifications) > 3:
            score += 5
        
        return min(score, max_score)
    
    def validate_task(self, task: Dict[str, Any]) -> bool:
        """
        Validiert eine Scraping-Aufgabe.
        
        Args:
            task: Task-Dictionary
            
        Returns:
            True wenn Task gültig ist, False sonst
        """
        required_fields = ['article_number', 'manufacturer']
        
        for field in required_fields:
            if field not in task or not task[field]:
                self.logger.error(f"Missing required field: {field}")
                return False
        
        # Check if manufacturer is supported
        manufacturer = task['manufacturer'].lower()
        if manufacturer not in self.manufacturers:
            self.logger.error(f"Unsupported manufacturer: {manufacturer}")
            return False
        
        return True
    
    async def scrape_batch(self, requests: List[ScrapeRequest], max_concurrent: int = 5) -> List[ScrapeResult]:
        """
        Scrapt eine Liste von Produkten concurrent.
        
        Args:
            requests: Liste von Scrape-Requests
            max_concurrent: Maximale Anzahl gleichzeitiger Requests
            
        Returns:
            Liste von ScrapeResults
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def scrape_single(request: ScrapeRequest) -> ScrapeResult:
            async with semaphore:
                task_dict = {
                    'article_number': request.article_number,
                    'manufacturer': request.manufacturer,
                    'product_name': request.product_name,
                    'timeout': request.timeout,
                    'use_selenium': request.use_selenium
                }
                
                result = await self.process_task(task_dict)
                return ScrapeResult(
                    success=result['success'],
                    data=ScrapedProduct(**result['data']) if result.get('data') else None,
                    error=result.get('error'),
                    processing_time=result.get('processing_time', 0.0),
                    retry_count=result.get('retry_count', 0),
                    cache_hit=result.get('cache_hit', False)
                )
        
        self.logger.info(f"Starting batch scrape of {len(requests)} items with {max_concurrent} concurrent workers")
        
        tasks = [scrape_single(request) for request in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Convert exceptions to failed results
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append(ScrapeResult(
                    success=False,
                    data=None,
                    error=str(result)
                ))
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_supported_manufacturers(self) -> List[str]:
        """
        Gibt eine Liste unterstützter Hersteller zurück.
        
        Returns:
            Liste der unterstützten Hersteller
        """
        return list(self.manufacturers.keys())
    
    def get_scraping_statistics(self) -> Dict[str, Any]:
        """
        Gibt aktuelle Scraping-Statistiken zurück.
        
        Returns:
            Dictionary mit Statistiken
        """
        stats = self.scraping_stats.copy()
        
        # Add cache statistics
        cache_size = len(self.cache.cache)
        stats['cache_size'] = cache_size
        
        # Add success rate
        total_requests = stats['total_requests']
        if total_requests > 0:
            stats['success_rate'] = (stats['successful_scrapes'] / total_requests) * 100
            stats['cache_hit_rate'] = (stats['cache_hits'] / total_requests) * 100
        else:
            stats['success_rate'] = 0.0
            stats['cache_hit_rate'] = 0.0
        
        return stats
    
    def clear_cache(self) -> None:
        """Leert den Scraping-Cache"""
        self.cache.cache.clear()
        self.logger.info("Scraping cache cleared")
    
    def cleanup_expired_cache(self) -> None:
        """Entfernt abgelaufene Cache-Einträge"""
        initial_size = len(self.cache.cache)
        self.cache.clear_expired()
        final_size = len(self.cache.cache)
        removed = initial_size - final_size
        
        self.logger.info(f"Removed {removed} expired cache entries")
    
    async def close(self) -> None:
        """Schließt alle Verbindungen und Ressourcen"""
        if self.session and not self.session.closed:
            await self.session.close()
        
        if self.selenium_driver:
            self.selenium_driver.quit()
        
        self.logger.info("Web Scraper Agent closed")
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Factory function for easy agent creation
def create_web_scraper_agent(config: Optional[Dict[str, Any]] = None) -> WebScraperAgent:
    """
    Factory-Funktion für die Erstellung eines Web Scraper Agents.
    
    Args:
        config: Optionale Konfiguration für den Agent
        
    Returns:
        Konfigurierter WebScraperAgent
    """
    if config is None:
        config = {
            'cache_duration_hours': 24,
            'capabilities': [
                'web_scraping',
                'data_extraction',
                'manufacturer_parsing',
                'concurrent_scraping',
                'rate_limiting',
                'caching'
            ],
            'settings': {
                'max_concurrent_requests': 5,
                'default_timeout': 30,
                'retry_attempts': 3,
                'use_selenium_fallback': True
            }
        }
    
    agent_id = f"web_scraper_{int(time.time())}"
    return WebScraperAgent(agent_id, config)


# Example usage and testing functions
async def example_usage():
    """Beispiel für die Verwendung des Web Scraper Agents"""
    
    # Create agent
    agent = create_web_scraper_agent()
    
    try:
        # Single scrape example
        task = {
            'article_number': '6202',
            'manufacturer': 'skf',
            'product_name': 'Deep groove ball bearing'
        }
        
        result = await agent.process_task(task)
        print("Single scrape result:", result)
        
        # Batch scrape example
        batch_requests = [
            ScrapeRequest(article_number='6203', manufacturer='skf'),
            ScrapeRequest(article_number='6204', manufacturer='fag'),
            ScrapeRequest(article_number='6205', manufacturer='nsk')
        ]
        
        batch_results = await agent.scrape_batch(batch_requests, max_concurrent=2)
        print(f"Batch scrape completed: {len(batch_results)} results")
        
        # Statistics
        stats = agent.get_scraping_statistics()
        print("Scraping statistics:", stats)
        
    finally:
        await agent.close()


if __name__ == "__main__":
    # Run example
    asyncio.run(example_usage())