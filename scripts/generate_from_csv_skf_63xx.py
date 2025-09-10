import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("skf_63xx_generator")


API_DIR = Path("central-cache/skf/api")
INPUT_CSV = Path("data/input/SKF/SKF_63xx.csv")
OUTPUT_DIR = Path("output/html")


@dataclass
class TechData:
    d: Optional[float] = None
    D: Optional[float] = None
    B: Optional[float] = None
    C: Optional[float] = None
    C0: Optional[float] = None
    n_ref: Optional[float] = None
    n_lim: Optional[float] = None
    clearance: Optional[str] = None
    seal: Optional[str] = None
    seal_type: Optional[str] = None
    cage: Optional[str] = None
    weight: Optional[float] = None


def _safe_get(d: Dict, *path, default=None):
    cur = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def load_skf_index() -> Dict[str, Dict]:
    idx: Dict[str, Dict] = {}
    if not API_DIR.exists():
        logger.error(f"SKF API-Verzeichnis fehlt: {API_DIR}")
        return idx
    for p in sorted(API_DIR.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and "results" in data:
            for item in data["results"]:
                vd = item.get("vollständige_daten") or {}
                des = vd.get("artikelnummer")
                if des:
                    idx[des] = vd
        elif isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                des = item.get("designation")
                vd = item.get("data") or item.get("vollständige_daten") or {}
                if des and vd:
                    idx[des] = vd
    logger.info(f"SKF Cache Index geladen: {len(idx)} Einträge")
    return idx


def extract_tech(vd: Dict) -> TechData:
    td = vd.get("technische_daten") or {}
    abm = td.get("abmessungen") or {}
    leist = td.get("leistung") or {}
    hm = td.get("hauptmerkmale") or {}

    def gv(section: Dict, key: str) -> Optional[float]:
        v = section.get(key) or {}
        try:
            return float(v.get("wert"))
        except Exception:
            return None

    return TechData(
        d=gv(abm, "Bohrungsdurchmesser"),
        D=gv(abm, "Außendurchmesser"),
        B=gv(abm, "Breite"),
        C=gv(leist, "Dynamische Tragzahl"),
        C0=gv(leist, "Statische Tragzahl"),
        n_ref=gv(leist, "Referenzdrehzahl"),
        n_lim=gv(leist, "Grenzdrehzahl"),
        clearance=(hm.get("Radiale Lagerluft") if isinstance(hm, dict) else None),
        seal=(hm.get("Dichtung") if isinstance(hm, dict) else None),
        seal_type=(hm.get("Art der Abdichtung") if isinstance(hm, dict) else None),
        cage=(hm.get("Käfig") if isinstance(hm, dict) else None),
        weight=(hm.get("Gewicht", {}).get("wert") if isinstance(hm, dict) and isinstance(hm.get("Gewicht"), dict) else None),
    )


def infer_seal_from_designation(designation: str) -> Tuple[str, str]:
    ds = designation.upper()
    # Return (short code, human readable)
    if "2RSH" in ds or "2RS1" in ds or "2RS" in ds:
        return ("2RS", "Beidseitige, kontaktierende Dichtungen")
    if "2Z" in ds or "ZZ" in ds:
        return ("2Z", "Beidseitige, berührungsfreie Deckscheiben")
    return ("offen", "Offene Ausführung ohne Dichtungen/Deckscheiben")


def infer_clearance_from_designation(designation: str) -> Optional[str]:
    ds = designation.upper()
    for c in ("C2", "CN", "C3", "C4", "C5"):
        if c in ds:
            return c
    return None


def build_intro(designation: str, series_label: str, td: TechData) -> str:
    seal_code, seal_text = infer_seal_from_designation(designation)
    parts: List[str] = []
    parts.append(f"Einreihiges Rillenkugellager der {series_label}-Reihe.")
    parts.append(seal_text + ".")
    parts.append("Geeignet für radiale sowie axiale Lastanteile in beide Richtungen.")
    parts.append("Werksseitig gefettet (bei abgedichteten Ausführungen) und auf geringen Wartungsaufwand ausgelegt.")
    return "\n".join(f"<p>{s}</p>" for s in parts)


def fmt_num(v: Optional[float], unit: str) -> str:
    if v is None:
        return "—"
    if unit == "r/min":
        # thin space thousands grouping
        return f"{int(v):,}".replace(",", "\u2009") + f" {unit}"
    if unit == "kN":
        return f"{v:.2f} {unit}".replace(".", ",")
    if unit == "kg":
        return f"{v:.4g} {unit}".replace(".", ",")
    if unit == "mm":
        return f"{int(v)} {unit}"
    return f"{v} {unit}"


def build_html(manufacturer: str, designation: str, tech: TechData, comparables: List[Tuple[str, TechData]]) -> str:
    # Title
    title_dims = (
        f" — {int(tech.d)} × {int(tech.D)} × {int(tech.B)} mm" if tech.d and tech.D and tech.B else ""
    )

    intro = build_intro(designation, "63", tech)

    # Technical data list items only if available
    items = []
    if tech.d and tech.D and tech.B:
        items.append(f"<li><strong>Abmessungen:</strong> d={int(tech.d)} mm × D={int(tech.D)} mm × B={int(tech.B)} mm</li>")
    seal_code, seal_text = infer_seal_from_designation(designation)
    # Prefer cache seal, fallback to derived
    seal_desc = tech.seal or seal_text
    items.append(f"<li><strong>Abdichtung/Abdeckung:</strong> {seal_desc}</li>")
    clearance = tech.clearance or infer_clearance_from_designation(designation)
    if clearance:
        items.append(f"<li><strong>Lagerluft:</strong> {clearance}</li>")
    if tech.C is not None and tech.C0 is not None:
        items.append(
            f"<li><strong>Tragzahlen:</strong> C={fmt_num(tech.C, 'kN')}, C₀={fmt_num(tech.C0, 'kN')}</li>"
        )
    if tech.n_ref is not None or tech.n_lim is not None:
        ref = fmt_num(tech.n_ref, "r/min") if tech.n_ref is not None else "—"
        lim = fmt_num(tech.n_lim, "r/min") if tech.n_lim is not None else "—"
        items.append(f"<li><strong>Drehzahlen:</strong> Referenz={ref}, Grenz={lim}</li>")
    if tech.weight is not None:
        items.append(f"<li><strong>Gewicht:</strong> {fmt_num(tech.weight, 'kg')}</li>")
    if tech.cage:
        items.append(f"<li><strong>Käfig:</strong> {tech.cage}</li>")

    tech_list = "\n".join(items)

    # Comparables table rows (same bore)
    rows = []
    for des, t in comparables:
        if t.d is None or tech.d is None or int(t.d) != int(tech.d):
            continue
        rows.append(
            "<tr>\n"
            f"<td>{des}</td>\n"
            f"<td>{fmt_num(t.D, 'mm')}</td>\n"
            f"<td>{fmt_num(t.B, 'mm')}</td>\n"
            f"<td>{fmt_num(t.C, 'kN')}</td>\n"
            f"<td>{fmt_num(t.n_lim or t.n_ref, 'r/min')}</td>\n"
            "</tr>\n"
        )
    if not rows:
        rows.append("<tr><td colspan=\"5\">Keine direkten Vergleichsprodukte mit identischer Bohrung gefunden.</td></tr>")
    table_rows = "".join(rows)

    # Build HTML
    html = f"""
<h2>{manufacturer} {designation}{title_dims}</h2>

<div class=\"product-intro\">
{intro}
</div>

<h3>Inhaltsverzeichnis</h3>
<ul>
<li><a href=\"#technische-daten\">Technische Daten</a></li>
<li><a href=\"#anwendungsbereiche\">Anwendungsbereiche</a></li>
<li><a href=\"#vergleichbare-produkte\">Vergleich / Auswahlkriterien</a></li>
<li><a href=\"#technische-faq\">Technische FAQ</a></li>
<li><a href=\"#zubehoer-kompatibilitaet\">Zubehör & Kompatibilität</a></li>
</ul>

<h3 id=\"technische-daten\">Technische Daten</h3>
<ul>
{tech_list}
</ul>

<h3 id=\"anwendungsbereiche\">Anwendungsbereiche</h3>
<ul>
<li>Elektromotoren</li>
<li>Getriebe und Pumpen</li>
<li>Allgemeiner Maschinenbau</li>
</ul>

<h3 id=\"vergleichbare-produkte\">Vergleich / Auswahlkriterien</h3>
<p>Vergleichbare Ausführungen (gleiche Bohrung {fmt_num(tech.d, 'mm') if tech.d is not None else '—'}) unterscheiden sich in Außen-Ø, Breite, Tragzahl und zulässiger Drehzahl.</p>
<table>
<thead>
<tr>
<th>Bezeichnung</th>
<th>Außen-Ø (mm)</th>
<th>Breite (mm)</th>
<th>Tragzahl C (kN)</th>
<th>Drehzahl (r/min)</th>
</tr>
</thead>
<tbody>
{table_rows}
</tbody>
</table>

<h3 id=\"technische-faq\">Technische FAQ</h3>
<div class=\"faq\">
<h4>Welche Bauform hat dieses Lager?</h4>
<p>Einreihiges Rillenkugellager, ausgelegt für radiale und begrenzte axiale Lasten.</p>
<h4>Was bedeuten 2RS1/2RSH bzw. 2Z?</h4>
<p>2RS1/2RSH kennzeichnet beidseitige, kontaktierende Dichtungen. 2Z steht für berührungsfreie Deckscheiben. Die Auswahl richtet sich nach Umgebungsbedingungen und Drehzahl.</p>
</div>

<h3 id=\"zubehoer-kompatibilitaet\">Zubehör & Kompatibilität</h3>
<p>Hinweise zu passendem Zubehör wie Wellendichtringen, Montagehilfen oder Abziehern sind anwendungsspezifisch. Bei Auswahl- oder Kompatibilitätsfragen unterstützt Sie die EDM GmbH &amp; Co. KG: <a href=\"mailto:info@edm-kassel.de\">info@edm-kassel.de</a>, Tel. 0561/4507000.</p>
"""
    return html


def main():
    index = load_skf_index()
    if not index:
        return

    if not INPUT_CSV.exists():
        logger.error(f"CSV nicht gefunden: {INPUT_CSV}")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Build quick lookup: designation -> TechData
    tech_map: Dict[str, TechData] = {}
    for des, vd in index.items():
        td = extract_tech(vd)
        tech_map[des] = td

    # Pre-collect comparable candidates (same bore, DGBB)
    # We'll pick a small superset; final filtering happens per product
    # Using common variants per code root when possible

    generated, skipped = 0, 0
    with INPUT_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            designation = (row.get('Art.Bez.1') or '').strip()
            if not designation:
                continue
            out_file = OUTPUT_DIR / f"SKF_{designation.replace('/', '_')}.html"
            # Always overwrite to keep content consistent with latest rules

            vd = index.get(designation)
            if not vd:
                logger.info(f"Kein Cache-Treffer für {designation}; generiere Minimaltext ohne Zahlen.")
                tech = TechData()
            else:
                tech = extract_tech(vd)

            # Gather comparables with same bore if available
            comps: List[Tuple[str, TechData]] = []
            if tech.d is not None:
                for des2, t2 in tech_map.items():
                    try:
                        if t2.d is not None and int(t2.d) == int(tech.d):
                            # Limit to classic 60/62/63/64 with exactly two digits after series (exclude 62203 etc.)
                            if re.match(r"^(60|62|63|64)\d{2}(?:$|[^0-9])", des2):
                                comps.append((des2, t2))
                    except Exception:
                        continue
                # Keep a compact set: prefer representative families
                def sort_key(x: Tuple[str, TechData]):
                    des2, t2 = x
                    # order 60xx < 62xx < 63xx < 64xx
                    order = {"60": 0, "62": 1, "63": 2, "64": 3}.get(des2[:2], 9)
                    return (order, t2.D or 0.0)
                comps = sorted(comps, key=sort_key)
                # Deduplicate by series root + D
                seen = set()
                uniq: List[Tuple[str, TechData]] = []
                for c in comps:
                    root = c[0][:4]  # e.g., 6203
                    key = (root, int(c[1].D) if c[1].D is not None else -1)
                    if key in seen:
                        continue
                    seen.add(key)
                    uniq.append(c)
                comps = [c for c in uniq if c[0] != designation][:4]

            html = build_html("SKF", designation, tech, comps)
            out_file.write_text(html, encoding="utf-8")
            logger.info(f"Generiert: {out_file.name}")
            generated += 1

    logger.info(f"Fertig. Generiert: {generated}, übersprungen: {skipped}")


if __name__ == "__main__":
    main()
