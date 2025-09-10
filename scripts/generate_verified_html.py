import argparse
import json
import os
import re
from typing import Dict, Optional, Any, List


HTML_DIR = os.path.join('output', 'html')
VERIF_DIR = os.path.join('output', 'verification')
CLASSIFIED_ALL = os.path.join('data', 'processed', 'products_classified_all.json')


def sanitize_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._+-]", "_", s).strip('_')


def basename_for(product: Dict[str, Any]) -> str:
    m = str(product.get('manufacturer') or 'Unknown')
    src = product.get('source_row') or {}
    d = str(src.get('Art.Bez.1') or product.get('full_designation') or '').strip()
    return f"{sanitize_name(m)}_{sanitize_name(d)}"


def load_classified() -> list:
    with open(CLASSIFIED_ALL, 'r', encoding='utf-8') as f:
        return json.load(f)


def find_skf_in_cache(article_number: Optional[int], designation: Optional[str]) -> Optional[Dict[str, Any]]:
    # Pick the most complete SKF cache snapshot if present
    base = os.path.join('central-cache', 'skf', 'api')
    if not os.path.isdir(base):
        return None
    # choose a file with "skf_all_products" if exists
    files = [os.path.join(base, f) for f in os.listdir(base) if f.startswith('skf_all_products_') and f.endswith('.json')]
    if not files:
        return None
    files.sort()
    path = files[-1]
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for item in data.get('results', []):
            csv = item.get('csv_data') or {}
            if article_number and str(csv.get('art_nr')) == str(article_number):
                return item
            if designation and str(csv.get('designation')).strip().upper() == str(designation).strip().upper():
                return item
    except Exception:
        return None
    return None


def find_fag_in_cache(designation: Optional[str]) -> Optional[Dict[str, Any]]:
    base = os.path.join('central-cache', 'fag', 'api')
    path = os.path.join(base, 'fag_products_complete.json')
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        w = data.get('waelzlager') or []
        if designation:
            for item in w:
                pid = str(item.get('produktId') or '')
                if pid.upper().startswith(str(designation).upper()):
                    return item
    except Exception:
        return None
    return None


def read_verification_json(basename: str) -> Optional[Dict[str, Any]]:
    path = os.path.join(VERIF_DIR, f'{basename}.json')
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def guess_manufacturer_from_citations(basename: str, default_mfg: str, designation: str) -> str:
    """Bestimme Hersteller über Zitations-Quellen oder Bezeichnung."""
    cit = os.path.join(HTML_DIR, 'citations', f'{basename}_citations.md')
    text = ''
    if os.path.exists(cit):
        try:
            with open(cit, 'r', encoding='utf-8') as f:
                text = f.read().lower()
        except Exception:
            text = ''
    des_up = (designation or '').upper()
    if 'skf.com' in text or '-2RSH' in des_up or '-2RS1' in des_up or des_up.startswith('SKF '):
        return 'SKF'
    if 'medias.schaeffler' in text or des_up.startswith('FAG ') or des_up.startswith('INA '):
        # Präferenz FAG wenn Bezeichnung mit FAG beginnt, sonst INA
        if des_up.startswith('FAG '):
            return 'FAG'
        if des_up.startswith('INA '):
            return 'INA'
        return default_mfg
    return default_mfg


def _format_de_number(val: float, decimals: int = 0, group: bool = True) -> str:
    s = f"{val:.{decimals}f}" if decimals > 0 else f"{int(round(val))}"
    # Tausender-Gruppierung (schmales Leerzeichen)
    if '.' in s:
        int_part, frac = s.split('.')
    else:
        int_part, frac = s, ''
    if group:
        int_part = re.sub(r"\B(?=(\d{3})+(?!\d))", " \u2009", int_part)
    if decimals > 0:
        return f"{int_part},{frac}"
    return int_part


def format_mm(val: Optional[float]) -> Optional[str]:
    if val is None:
        return None
    # mm immer ohne Nachkommastellen, Deutschformat
    return f"{_format_de_number(float(val), 0)} mm"


def format_kn(val: Optional[float]) -> Optional[str]:
    if val is None:
        return None
    v = float(val)
    # 2 Nachkommastellen in DE-Format
    if v.is_integer():
        return f"{_format_de_number(v, 0)} kN"
    return f"{_format_de_number(v, 2)} kN"


def format_speed(val: Optional[float]) -> Optional[str]:
    if val is None:
        return None
    v = float(val)
    # Werte < 1000 interpretiert als Tausender (SKF z.B. 12 → 12 000)
    num = v * 1000 if v < 1000 else v
    return f"{_format_de_number(num, 0)} U/min"


def _bearing_type(product_code: str) -> Optional[str]:
    pc = (product_code or '').upper()
    if re.match(r"^(60|62|63|64)\d{2}$", pc):
        return 'DGBB'  # Rillenkugellager
    if re.match(r"^(213|222|223)\d{2}$", pc):
        return 'SRB'   # Pendelrollenlager
    if re.match(r"^20\d{3}$", pc):
        return 'BARREL'  # Tonnenlager
    return None


def _bore_from_code(product_code: str) -> Optional[int]:
    pc = (product_code or '').strip()
    m = re.search(r"(\d{4,5})", pc)
    if not m:
        return None
    code = m.group(1)
    size = code[-2:]
    table = {"00":10, "01":12, "02":15, "03":17}
    if size in table:
        return table[size]
    try:
        return int(size)
    except Exception:
        return None


def build_html(product: Dict[str, Any], basename: str, cache_obj: Optional[Dict[str, Any]], verif: Optional[Dict[str, Any]], all_products: Optional[List[Dict[str, Any]]] = None) -> str:
    src = product.get('source_row') or {}
    mfg = product.get('manufacturer') or 'Unknown'
    designation = src.get('Art.Bez.1') or product.get('full_designation') or ''
    dims_d = dims_D = dims_B = None
    c_dyn = c_stat = speed_lim = None
    extras: Dict[str, Any] = {}

    # Prefer central-cache where available
    if cache_obj and 'vollständige_daten' in cache_obj:
        tdat = cache_obj['vollständige_daten'].get('technische_daten') or {}
        abm = (tdat.get('abmessungen') or {})
        dims_d = (abm.get('Bohrungsdurchmesser') or {}).get('wert')
        dims_D = (abm.get('Außendurchmesser') or {}).get('wert')
        dims_B = (abm.get('Breite') or {}).get('wert')
        leist = tdat.get('leistung') or {}
        c_dyn = (leist.get('Dynamische Tragzahl') or {}).get('wert')
        c_stat = (leist.get('Statische Tragzahl') or {}).get('wert')
        speed_lim = (leist.get('Grenzdrehzahl') or {}).get('wert')
        extras = tdat.get('hauptmerkmale') or {}
        overview = (cache_obj['vollständige_daten'].get('langbeschreibung') or '').strip()
        bullet1_3 = cache_obj['vollständige_daten'].get('vorteile') or []
    elif cache_obj and 'hauptabmessungen' in cache_obj:
        abm = cache_obj.get('hauptabmessungen') or {}
        dims_d = ((abm.get('bohrungsdurchmesser_d') or {}).get('wert'))
        dims_D = ((abm.get('aussendurchmesser_D') or {}).get('wert'))
        dims_B = ((abm.get('breite_B') or {}).get('wert'))
        trag = cache_obj.get('tragzahlen') or {}
        c_dyn = ((trag.get('dynamisch_radial_Cr') or {}).get('wert'))
        c_stat = ((trag.get('statisch_radial_C0r') or {}).get('wert'))
        dr = cache_obj.get('drehzahlen') or {}
        speed_lim = ((dr.get('grenzdrehzahl') or {}).get('wert'))
        extras = cache_obj.get('konstruktionsmerkmale') or {}
        overview = ''
        bullet1_3 = []
    else:
        overview = ''
        bullet1_3 = []

    # Fallback to verification scraped values if cache missing
    if verif and verif.get('scraped'):
        s = verif['scraped']
        dims_d = dims_d or s.get('dim_bore')
        dims_D = dims_D or s.get('dim_od')
        dims_B = dims_B or s.get('dim_width')
        c_dyn = c_dyn or s.get('c_dynamic')
        c_stat = c_stat or s.get('c0_static')
        speed_lim = speed_lim or s.get('limiting_speed')

    # Title + intro
    title_dims = ''
    if dims_d and dims_D and dims_B:
        title_dims = f" - Rillenkugellager {int(dims_d)}x{int(dims_D)}x{int(dims_B)} mm"
    title = f"<h2>{mfg} {designation} – Rillenkugellager {int(dims_d)}x{int(dims_D)}x{int(dims_B)} mm</h2>" if (dims_d and dims_D and dims_B) else f"<h2>{mfg} {designation}</h2>"

    intro_lines = []
    for t in bullet1_3[:3]:
        if isinstance(t, str) and t.strip():
            intro_lines.append(t.strip())
    if not intro_lines and overview:
        intro_lines.append(overview[:220])
    if not intro_lines:
        intro_lines.append("Einreihiges Kugellager, robuste Standardbauform mit zuverlässiger Abdichtung.")
    intro_html = "\n".join(f"<p>{line}</p>" for line in intro_lines)
    intro = f"<div class=\"product-intro\">\n{intro_html}\n</div>"

    # Technische Daten list
    items = []
    if dims_d and dims_D and dims_B:
        items.append(f"<li><strong>Abmessungen:</strong> d={format_mm(dims_d)} × D={format_mm(dims_D)} × B={format_mm(dims_B)}</li>")
    if extras.get('Dichtung') or extras.get('dichtung'):
        items.append(f"<li><strong>Dichtung:</strong> {extras.get('Dichtung') or extras.get('dichtung')}</li>")
    if c_dyn is not None:
        items.append(f"<li><strong>Dynamische Tragzahl (C):</strong> {format_kn(c_dyn)}</li>")
    if c_stat is not None:
        items.append(f"<li><strong>Statische Tragzahl (C₀):</strong> {format_kn(c_stat)}</li>")
    if speed_lim is not None:
        items.append(f"<li><strong>Grenzdrehzahl:</strong> {format_speed(speed_lim)}</li>")
    if extras.get('Gewicht') and isinstance(extras['Gewicht'], dict):
        w = extras['Gewicht'].get('wert')
        if w:
            items.append(f"<li><strong>Gewicht:</strong> {w} kg</li>")
    if extras.get('Radiale Lagerluft') or extras.get('radialluft'):
        items.append(f"<li><strong>Lagerluft:</strong> {extras.get('Radiale Lagerluft') or extras.get('radialluft')}</li>")
    if extras.get('Käfig') or extras.get('kaefig'):
        items.append(f"<li><strong>Käfig:</strong> {extras.get('Käfig') or extras.get('kaefig')}</li>")

    tech = "<h3>Technische Daten</h3>\n<ul>\n    " + "\n    ".join(items) + "\n</ul>"

    # Vergleichstabelle auf Basis Bohrung und Lagertyp
    rows_html = []
    try:
        bore = product.get('bore_mm') or _bore_from_code(product.get('product_code',''))
        ptype = _bearing_type(product.get('product_code',''))
        if all_products and bore and ptype:
            # Kandidaten: gleiche Bohrung, gleicher Typ (Serienfamilie)
            fam = {'DGBB': ('60','62','63','64'), 'SRB': ('213','222','223'), 'BARREL': ('20',)}.get(ptype, ())
            def same_family(pc: str) -> bool:
                return any((pc or '').startswith(prefix) for prefix in fam)
            cand = []
            for q in all_products:
                if q is product:
                    continue
                qb = q.get('bore_mm') or _bore_from_code(q.get('product_code',''))
                if qb != bore:
                    continue
                if not same_family(str(q.get('product_code',''))):
                    continue
                qsrc = q.get('source_row') or {}
                qdes = qsrc.get('Art.Bez.1') or q.get('full_designation') or ''
                # versuche Durchmesser/Breite aus Cache
                qcache = None
                qmfg = q.get('manufacturer') or 'Unknown'
                if qmfg.upper() == 'SKF':
                    qcache = find_skf_in_cache(q.get('article_number'), qsrc.get('Art.Bez.1'))
                elif qmfg.upper() in ('FAG','INA'):
                    qcache = find_fag_in_cache(qsrc.get('Art.Bez.1'))
                qD = qB = None
                if qcache and 'vollständige_daten' in (qcache or {}):
                    abm_q = (qcache['vollständige_daten'].get('technische_daten') or {}).get('abmessungen') or {}
                    qD = (abm_q.get('Außendurchmesser') or {}).get('wert')
                    qB = (abm_q.get('Breite') or {}).get('wert')
                elif qcache and 'hauptabmessungen' in (qcache or {}):
                    abm_q = qcache.get('hauptabmessungen') or {}
                    qD = ((abm_q.get('aussendurchmesser_D') or {}).get('wert'))
                    qB = ((abm_q.get('breite_B') or {}).get('wert'))
                rows_html.append(
                    f"<tr><td>{sanitize_name(qdes)}</td><td>{format_mm(qD) or '-'}</td><td>{format_mm(qB) or '-'}</td><td>-</td><td>-</td></tr>"
                )
    except Exception:
        pass
    compare = (
        "<h3>Vergleichbare Produkte (gleiche Bohrung)</h3>\n"
        "<table>\n<thead><tr><th>Bezeichnung</th><th>Außen-Ø (mm)</th><th>Breite (mm)</th><th>Dyn. Tragzahl C (kN)</th><th>Anmerkung</th></tr></thead>\n<tbody>\n"
        + ("\n".join(rows_html) if rows_html else "<tr><td colspan=\"5\">Keine direkten Vergleichsprodukte vorhanden.</td></tr>")
        + "\n</tbody>\n</table>"
    )

    # Simple placeholder for comparison + FAQ (kept minimal to respect existing structure)
    faq = "<h3>Technische FAQ</h3>\n<div class=\"faq\">\n  <h4>Welche Bauform hat dieses Lager?</h4>\n  <p>Einreihiges Rillenkugellager, geeignet für Radial- und begrenzte Axiallasten.</p>\n</div>"

    return "\n\n".join([title, intro, tech, compare, faq])


def main():
    ap = argparse.ArgumentParser(description='Generiere verifizierte HTML-Texte aus central-cache und/oder Verifier-Outputs.')
    ap.add_argument('--filter', type=str, default=None, help='Substring-Filter für Basename (Hersteller_Bezeichnung)')
    ap.add_argument('--limit', type=int, default=5, help='Max number of products to generate')
    args = ap.parse_args()

    os.makedirs(HTML_DIR, exist_ok=True)
    products = load_classified()

    count = 0
    for p in products:
        base = basename_for(p)
        if args.filter and args.filter.lower() not in base.lower():
            continue
        article = p.get('article_number')
        designation = (p.get('source_row') or {}).get('Art.Bez.1') or p.get('full_designation')
        cache_obj = None
        if (p.get('manufacturer') or '').upper() == 'SKF':
            cache_obj = find_skf_in_cache(article, designation)
        elif (p.get('manufacturer') or '').upper() in ('FAG', 'INA'):
            cache_obj = find_fag_in_cache(designation)
        # Hersteller bei Unknown aus Zitaten/Bezeichnung ableiten
        if (p.get('manufacturer') or 'Unknown') == 'Unknown':
            m_guess = guess_manufacturer_from_citations(base, 'Unknown', designation or '')
            if m_guess != 'Unknown':
                p['manufacturer'] = m_guess
                new_base = basename_for(p)
            else:
                new_base = base
        else:
            new_base = base

        verif = read_verification_json(new_base)
        html = build_html(p, new_base, cache_obj, verif, products)

        path = os.path.join(HTML_DIR, f'{new_base}.html')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        # Altes Unknown-* entfernen, wenn neues geschrieben wurde
        if new_base != base:
            old_path = os.path.join(HTML_DIR, f'{base}.html')
            if os.path.exists(old_path):
                try:
                    os.remove(old_path)
                except Exception:
                    pass
        print(f'Wrote {path}')
        count += 1
        if args.limit and count >= args.limit:
            break


if __name__ == '__main__':
    main()
