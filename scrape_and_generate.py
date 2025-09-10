
import json
import re
import sys
import time
from bs4 import BeautifulSoup
from scripts.mcp_client import MCPClient

def get_product_data_from_html(html_content: str, designation: str) -> dict:
    soup = BeautifulSoup(html_content, 'html.parser')
    product_data = {
        'full_designation': designation,
        'manufacturer': 'SKF',
        'overview': '',
        'dimensions': {},
        'ratings': {},
        'speeds': {},
        'technical_table': {},
        'faqs': []
    }

    try:
        overview_elem = soup.find('p', {'data-testid': 'product-description'})
        if overview_elem:
            product_data['overview'] = overview_elem.text.strip()

        specs_table = soup.find('table', {'data-testid': 'specifications'})
        if specs_table:
            rows = specs_table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    key = cells[0].text.strip()
                    value = cells[1].text.strip()
                    product_data['technical_table'][key] = value

                    if 'Bohrungsdurchmesser' in key:
                        product_data['dimensions']['d_mm'] = value
                    elif 'Außendurchmesser' in key:
                        product_data['dimensions']['D_mm'] = value
                    elif 'Breite' in key:
                        product_data['dimensions']['B_mm'] = value
                    elif 'Dynamische Tragzahl' in key:
                        product_data['ratings']['C_kN'] = value
                    elif 'Statische Tragzahl' in key:
                        product_data['ratings']['C0_kN'] = value
                    elif 'Grenzdrehzahl' in key:
                        product_data['speeds']['limiting_rpm'] = value

    except Exception as e:
        print(f'Error parsing HTML for {designation}: {e}', file=sys.stderr)

    return product_data

def generate_html_from_data(product_data: dict) -> str:
    return f'''
<h2>{product_data.get('manufacturer', 'SKF')} {product_data.get('full_designation', 'N/A')}</h2>
<div class="product-intro">
<p>{product_data.get('overview', 'Das ' + product_data.get('full_designation', 'N/A') + ' ist ein Produkt von SKF.')}</p>
</div>
<h3>Technische Daten</h3>
<ul>
    <li><strong>Bohrungsdurchmesser:</strong> {product_data.get('dimensions', {}).get('d_mm', 'N/A')}</li>
    <li><strong>Außendurchmesser:</strong> {product_data.get('dimensions', {}).get('D_mm', 'N/A')}</li>
    <li><strong>Breite:</strong> {product_data.get('dimensions', {}).get('B_mm', 'N/A')}</li>
    <li><strong>Dynamische Tragzahl:</strong> {product_data.get('ratings', {}).get('C_kN', 'N/A')}</li>
    <li><strong>Statische Tragzahl:</strong> {product_data.get('ratings', {}).get('C0_kN', 'N/A')}</li>
    <li><strong>Grenzdrehzahl:</strong> {product_data.get('speeds', {}).get('limiting_rpm', 'N/A')}</li>
</ul>
'''

client = MCPClient()
designation = '6204-2RSH'
url = f'https://www.skf.com/de/products/productid-{designation}'

try:
    client.navigate(url)
    try:
        client.wait_for('table[data-testid="specifications"]', timeout_ms=10000)
    except Exception as e:
        print(f'Could not find specifications table for {designation}. Trying to continue. Error: {e}', file=sys.stderr)
        try:
            client.wait_for('h1[data-testid="product-name"]', timeout_ms=5000)
        except Exception as e2:
            print(f'Could not even find product name for {designation}. Giving up. Error: {e2}', file=sys.stderr)
            sys.exit(1)

    html_content = client.get_outer_html()

    product_data = get_product_data_from_html(html_content, designation)
    html_output = generate_html_from_data(product_data)

    print(html_output)

except Exception as e:
    print(f'Error processing {designation}: {e}', file=sys.stderr)
