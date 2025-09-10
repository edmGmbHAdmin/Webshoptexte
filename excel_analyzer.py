"""
Excel-Analyzer für Produktdatenextraktion
Analysiert Excel-Dateien mit Wälzlager-Produktdaten
"""

import pandas as pd
import json
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import os

class ProductExcelAnalyzer:
    """Analysiert Excel-Dateien mit Produktdaten und extrahiert strukturierte Informationen"""
    
    def __init__(self):
        self.manufacturer_patterns = {
            'SKF': [r'^SKF\s', r'SKF.*', r'\bSKF\b'],
            'FAG': [r'^FAG\s', r'FAG.*', r'\bFAG\b'],
            'INA': [r'^INA\s', r'INA.*', r'\bINA\b'],
            'NSK': [r'^NSK\s', r'NSK.*', r'\bNSK\b'],
            'NTN': [r'^NTN\s', r'NTN.*', r'\bNTN\b']
        }
        
        self.product_group_patterns = {
            'Rillenkugellager': [
                r'^6\d{3}',     # 6xxx Serie
                r'^60\d{2}',    # 6000er Serie
                r'^61\d{2}',    # 6100er Serie  
                r'^62\d{2}',    # 6200er Serie
                r'^63\d{2}',    # 6300er Serie
                r'^64\d{2}'     # 6400er Serie
            ],
            'Pendelrollenlager': [
                r'^22\d{3}',    # 22xxx Serie
                r'^23\d{3}',    # 23xxx Serie
                r'^24\d{3}'     # 24xxx Serie
            ],
            'Zylinderrollenlager': [
                r'^NU\d+',      # NU Serie
                r'^NJ\d+',      # NJ Serie
                r'^NUP\d+',     # NUP Serie
                r'^N\d+'        # N Serie
            ],
            'Kegelrollenlager': [
                r'^30\d{3}',    # 30xxx Serie
                r'^31\d{3}',    # 31xxx Serie
                r'^32\d{3}',    # 32xxx Serie
                r'^33\d{3}'     # 33xxx Serie
            ],
            'Nadellager': [
                r'^NK\d+',      # NK Serie
                r'^NA\d+',      # NA Serie
                r'^HK\d+',      # HK Serie
                r'^BK\d+'       # BK Serie
            ]
        }
    
    def identify_manufacturer(self, text: str) -> str:
        """Identifiziert den Hersteller anhand von Textmustern"""
        if not text:
            return "Unbekannt"
            
        text = str(text).upper().strip()
        
        for manufacturer, patterns in self.manufacturer_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return manufacturer
        
        return "Unbekannt"
    
    def classify_product_group(self, article_number: str, description: str = "") -> str:
        """Klassifiziert die Produktgruppe anhand der Artikelnummer und Beschreibung"""
        if not article_number:
            return "Unbekannt"
        
        article_clean = str(article_number).strip().upper()
        desc_clean = str(description).upper().strip() if description else ""
        
        # Prüfe alle Produktgruppenmuster
        for product_group, patterns in self.product_group_patterns.items():
            for pattern in patterns:
                if re.search(pattern, article_clean) or re.search(pattern, desc_clean):
                    return product_group
        
        return "Sonstige Lager"
    
    def extract_technical_data(self, row: pd.Series) -> Dict[str, Any]:
        """Extrahiert technische Daten aus einer Excel-Zeile"""
        technical_data = {}
        
        # Durchsuche alle Spalten nach technischen Informationen
        for col in row.index:
            if pd.notna(row[col]) and str(row[col]).strip():
                col_lower = str(col).lower()
                value = str(row[col]).strip()
                
                # Relevante technische Spalten identifizieren
                if any(keyword in col_lower for keyword in ['durchmesser', 'breite', 'höhe', 'gewicht', 'material', 'dichtung']):
                    technical_data[col] = value
                elif re.search(r'[dDbBhH]\s*[=:]', value):  # d=xx, B=yy etc.
                    technical_data[col] = value
        
        return technical_data
    
    def clean_text(self, text: Any) -> str:
        """Bereinigt Text von Leerzeichen und Sonderzeichen"""
        if pd.isna(text):
            return ""
        return str(text).strip()
    
    def analyze_excel_file(self, file_path: str, max_rows: int = 10) -> Dict[str, Any]:
        """Analysiert Excel-Datei und extrahiert Produktdaten"""
        try:
            # Excel-Datei laden
            print(f"Lade Excel-Datei: {file_path}")
            df = pd.read_excel(file_path, engine='openpyxl')
            
            print(f"Gefundene Spalten: {list(df.columns)}")
            print(f"Anzahl Zeilen gesamt: {len(df)}")
            
            # Erste Zeilen für Analyse begrenzen
            df_limited = df.head(max_rows)
            
            products = []
            
            # Spalten identifizieren
            article_col = None
            desc1_col = None
            desc2_col = None
            
            for col in df.columns:
                col_lower = str(col).lower()
                if 'art.nr' in col_lower or 'artikelnr' in col_lower or 'artikel-nr' in col_lower:
                    article_col = col
                elif 'art.bez.1' in col_lower or 'beschreibung' in col_lower and desc1_col is None:
                    desc1_col = col
                elif 'art.bez.2' in col_lower or ('bez' in col_lower and desc1_col is not None):
                    desc2_col = col
            
            print(f"Identifizierte Spalten:")
            print(f"  Artikelnummer: {article_col}")
            print(f"  Beschreibung 1: {desc1_col}")  
            print(f"  Beschreibung 2: {desc2_col}")
            
            # Zeilen verarbeiten
            for idx, row in df_limited.iterrows():
                article_number = self.clean_text(row.get(article_col, "")) if article_col else ""
                description_1 = self.clean_text(row.get(desc1_col, "")) if desc1_col else ""
                description_2 = self.clean_text(row.get(desc2_col, "")) if desc2_col else ""
                
                # Skip leere Zeilen
                if not article_number and not description_1:
                    continue
                
                # Kombiniere Beschreibungen für bessere Analyse
                combined_desc = f"{description_1} {description_2}".strip()
                
                # Hersteller und Produktgruppe identifizieren
                manufacturer = self.identify_manufacturer(combined_desc)
                if manufacturer == "Unbekannt":
                    manufacturer = self.identify_manufacturer(article_number)
                
                product_group = self.classify_product_group(article_number, combined_desc)
                
                # Technische Daten extrahieren
                technical_data = self.extract_technical_data(row)
                
                product = {
                    "row_index": int(idx) + 1,
                    "article_number": article_number,
                    "description_1": description_1,
                    "description_2": description_2,
                    "manufacturer": manufacturer,
                    "product_group": product_group,
                    "technical_data": technical_data
                }
                
                products.append(product)
                
                print(f"Produkt {len(products)}: {article_number} -> {manufacturer} - {product_group}")
            
            # Ergebnis strukturieren
            result = {
                "products": products,
                "total_count": len(products),
                "processing_date": datetime.now().isoformat(),
                "source_file": file_path,
                "metadata": {
                    "total_rows_in_file": len(df),
                    "processed_rows": max_rows,
                    "identified_columns": {
                        "article_number": article_col,
                        "description_1": desc1_col,
                        "description_2": desc2_col
                    }
                }
            }
            
            return result
            
        except Exception as e:
            print(f"Fehler beim Analysieren der Excel-Datei: {e}")
            raise
    
    def save_to_json(self, data: Dict[str, Any], output_path: str):
        """Speichert die Analyseergebnisse als JSON"""
        # Verzeichnis erstellen falls nicht vorhanden
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"Ergebnisse gespeichert in: {output_path}")

def main():
    """Hauptfunktion für die Excel-Analyse"""
    input_file = r"C:\Users\WST-EDM-01\Documents\Webshoptexte\data\raw\products.xlsx"
    output_file = r"C:\Users\WST-EDM-01\Documents\Webshoptexte\data\processed\test_products.json"
    
    analyzer = ProductExcelAnalyzer()
    
    try:
        # Excel-Datei analysieren (nur erste 10 Zeilen)
        print("=" * 60)
        print("EXCEL-PRODUKTDATENANALYSE")
        print("=" * 60)
        
        result = analyzer.analyze_excel_file(input_file, max_rows=10)
        
        # Ergebnisse speichern
        analyzer.save_to_json(result, output_file)
        
        # Zusammenfassung ausgeben
        print("\n" + "=" * 60)
        print("ZUSAMMENFASSUNG")
        print("=" * 60)
        print(f"Verarbeitete Produkte: {result['total_count']}")
        print(f"Verarbeitungsdatum: {result['processing_date']}")
        
        if result['products']:
            manufacturers = {}
            product_groups = {}
            
            for product in result['products']:
                # Hersteller zählen
                manufacturer = product['manufacturer']
                manufacturers[manufacturer] = manufacturers.get(manufacturer, 0) + 1
                
                # Produktgruppen zählen  
                group = product['product_group']
                product_groups[group] = product_groups.get(group, 0) + 1
            
            print("\nHersteller-Verteilung:")
            for manufacturer, count in manufacturers.items():
                print(f"  {manufacturer}: {count}")
            
            print("\nProduktgruppen-Verteilung:")
            for group, count in product_groups.items():
                print(f"  {group}: {count}")
        
        print(f"\nOutput-Datei: {output_file}")
        
    except Exception as e:
        print(f"FEHLER: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())