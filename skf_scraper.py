import csv
import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional
import requests
from dataclasses import dataclass, asdict
from urllib.parse import quote
from bs4 import BeautifulSoup

# Logging einrichten
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SKFProduct:
    """SKF Produktdaten"""
    designation: str
    category: Optional[str] = None
    long_description: Optional[str] = None
    benefits: Optional[List[str]] = None
    photo_url: Optional[str] = None
    specifications: Optional[Dict] = None
    error: Optional[str] = None

class SKFScraper:
    """Scraper für SKF Produktdaten"""
    
    BASE_URL = "https://www.skf.com/at/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-"
    
    def __init__(self, output_dir: str = "data/output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'de-DE,de;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def get_product_data(self, designation: str) -> SKFProduct:
        """Produktdaten von SKF abrufen"""
        try:
            logger.info(f"Scraping SKF Produkt: {designation}")
            
            # Verschiedene URL-Varianten versuchen
            urls = [
                f"https://www.skf.com/at/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-{designation}",
                f"https://www.skf.com/de/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-{designation}",
                f"https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-{designation}"
            ]
            
            for url in urls:
                try:
                    response = self.session.get(url, timeout=15)
                    if response.status_code == 200:
                        break
                except:
                    continue
            else:
                logger.warning(f"Keine gültige URL gefunden für: {designation}")
                return SKFProduct(
                    designation=designation,
                    error="Produkt nicht gefunden"
                )
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Daten extrahieren
            product_data = SKFProduct(designation=designation)
            
            # Kategorie
            breadcrumb = soup.find('nav', {'aria-label': 'Breadcrumb'})
            if breadcrumb:
                categories = breadcrumb.find_all('a')
                if categories:
                    product_data.category = categories[-1].text.strip()
            
            # Beschreibung
            desc_elem = soup.find('div', class_='product-description')
            if not desc_elem:
                desc_elem = soup.find('div', {'data-testid': 'product-description'})
            if desc_elem:
                product_data.long_description = desc_elem.text.strip()
            
            # Benefits
            benefits_section = soup.find('div', class_='benefits')
            if benefits_section:
                benefits = benefits_section.find_all('li')
                product_data.benefits = [b.text.strip() for b in benefits]
            
            # Bild-URL
            img_elem = soup.find('img', {'alt': designation})
            if not img_elem:
                img_elem = soup.find('img', class_='product-image')
            if img_elem and img_elem.get('src'):
                product_data.photo_url = img_elem['src']
                if not product_data.photo_url.startswith('http'):
                    product_data.photo_url = f"https://www.skf.com{product_data.photo_url}"
            
            # Spezifikationen
            specs_table = soup.find('table', class_='specifications')
            if not specs_table:
                specs_table = soup.find('table', {'data-testid': 'specifications'})
            
            if specs_table:
                specs = {}
                rows = specs_table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].text.strip()
                        value = cells[1].text.strip()
                        if key and value:
                            specs[key] = value
                product_data.specifications = specs
            
            return product_data
                
        except requests.RequestException as e:
            logger.error(f"Fehler beim Abrufen von {designation}: {str(e)}")
            return SKFProduct(
                designation=designation,
                error=f"Request-Fehler: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unerwarteter Fehler bei {designation}: {str(e)}")
            return SKFProduct(
                designation=designation,
                error=f"Unerwarteter Fehler: {str(e)}"
            )
    
    def process_csv(self, csv_path: str, limit: Optional[int] = None):
        """CSV-Datei verarbeiten und SKF-Produkte scrapen"""
        csv_path = Path(csv_path)
        
        if not csv_path.exists():
            logger.error(f"CSV-Datei nicht gefunden: {csv_path}")
            return
        
        skf_products = []
        
        # CSV lesen
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            
            for idx, row in enumerate(reader):
                if limit and idx >= limit:
                    break
                
                # Nur SKF-Produkte verarbeiten
                if 'SKF' in row.get('Art.Bez.2', ''):
                    designation = row.get('Art.Bez.1', '').strip()
                    
                    if designation:
                        skf_products.append(designation)
        
        logger.info(f"Gefundene SKF-Produkte: {len(skf_products)}")
        
        # Produkte scrapen
        results = []
        for designation in skf_products:
            product = self.get_product_data(designation)
            results.append(asdict(product))
            
            # Einzeldatei speichern
            output_file = self.output_dir / f"{designation.replace('/', '_')}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(product), f, indent=2, ensure_ascii=False)
            
            logger.info(f"Gespeichert: {output_file}")
            
            # Rate limiting
            time.sleep(1)
        
        # Gesamtergebnis speichern
        summary_file = self.output_dir / "skf_products_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Zusammenfassung gespeichert: {summary_file}")
        
        # Statistik ausgeben
        successful = len([r for r in results if not r.get('error')])
        failed = len([r for r in results if r.get('error')])
        
        logger.info(f"\nVerarbeitung abgeschlossen:")
        logger.info(f"  - Erfolgreich: {successful}")
        logger.info(f"  - Fehlgeschlagen: {failed}")
        logger.info(f"  - Gesamt: {len(results)}")

def main():
    """Hauptfunktion"""
    scraper = SKFScraper()
    
    # CSV-Datei verarbeiten
    csv_file = "data/input/products_test_part1.csv"
    
    # Nur die ersten 10 SKF-Produkte zum Testen
    scraper.process_csv(csv_file, limit=10)

if __name__ == "__main__":
    main()