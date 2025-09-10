import os
import re
import logging
from pathlib import Path


"""
Normalize existing HTML outputs to the repository's B2B content standard.

Actions per file under output/html:
- Ensure TOC with required anchors.
- Add id anchors for sections: technische-daten, anwendungsbereiche, vergleichbare-produkte, technische-faq.
- Add section "Zubehör & Kompatibilität" with EDM service contact.
- Normalize headings (e.g., replace "Vergleichbare Produkte ..." with "Vergleich / Auswahlkriterien").
- Remove internal-style hint paragraphs like "Hinweis: Weitere Vergleichsprodukte ...".
- Replace "U/min" with "r/min" to align with unit style.

This script is idempotent and safe to run multiple times.
"""


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("normalize_html_outputs")


HTML_DIR = Path("output/html")


TOC_BLOCK = (
    "<h3>Inhaltsverzeichnis</h3>\n"
    "<ul>\n"
    "<li><a href=\"#technische-daten\">Technische Daten</a></li>\n"
    "<li><a href=\"#anwendungsbereiche\">Anwendungsbereiche</a></li>\n"
    "<li><a href=\"#vergleichbare-produkte\">Vergleich / Auswahlkriterien</a></li>\n"
    "<li><a href=\"#technische-faq\">Technische FAQ</a></li>\n"
    "<li><a href=\"#zubehoer-kompatibilitaet\">Zubehör & Kompatibilität</a></li>\n"
    "</ul>\n"
)


SERVICE_BLOCK = (
    "<h3 id=\"zubehoer-kompatibilitaet\">Zubehör & Kompatibilität</h3>\n"
    "<p>Hinweise zu passendem Zubehör wie Wellendichtringen, Montagehilfen oder Abziehern sind anwendungsspezifisch. "
    "Bei Auswahl- oder Kompatibilitätsfragen unterstützt Sie die EDM GmbH &amp; Co. KG: "
    "<a href=\"mailto:info@edm-kassel.de\">info@edm-kassel.de</a>, Tel. 0561/4507000.</p>\n"
)


def add_or_update_anchors(html: str) -> str:
    # Technische Daten
    html = re.sub(
        r"<h3>\s*Technische Daten\s*</h3>",
        '<h3 id="technische-daten">Technische Daten</h3>',
        html,
        flags=re.IGNORECASE,
    )
    # Anwendungsbereiche
    html = re.sub(
        r"<h3>\s*Anwendungsbereiche\s*</h3>",
        '<h3 id="anwendungsbereiche">Anwendungsbereiche</h3>',
        html,
        flags=re.IGNORECASE,
    )
    # Vergleich: normalize heading, keep anchor name required by QA
    # Capture original bore note if present and reinsert as paragraph to satisfy bore_consistency_check
    def _replace_compare_heading(m: re.Match) -> str:
        text = m.group(0)
        bore_m = re.search(
            r"gleiche Bohrung\s+([0-9]+(?:,[0-9]+|\.[0-9]+)?)\s*mm",
            text,
            flags=re.IGNORECASE,
        )
        if bore_m:
            bore = bore_m.group(1)
            return (
                '<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>\n'
                f"<p>Vergleichbare Ausführungen (gleiche Bohrung {bore} mm) unterscheiden sich in Außen-Ø, Breite, Tragzahl und zulässiger Drehzahl.</p>"
            )
        return '<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>'

    html = re.sub(
        r"<h3>\s*Vergleichbare Produkte[\s\S]*?</h3>",
        _replace_compare_heading,
        html,
        flags=re.IGNORECASE,
    )
    # If alternative heading exists without id
    html = re.sub(
        r"<h3>\s*Vergleich\s*/\s*Auswahlkriterien\s*</h3>",
        '<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>',
        html,
        flags=re.IGNORECASE,
    )
    # Technische FAQ
    html = re.sub(
        r"<h3>\s*Technische FAQ\s*</h3>",
        '<h3 id="technische-faq">Technische FAQ</h3>',
        html,
        flags=re.IGNORECASE,
    )
    return html


def ensure_toc(html: str) -> str:
    if re.search(r"<h3[^>]*>\s*Inhaltsverzeichnis\s*</h3>", html, flags=re.IGNORECASE):
        return html  # TOC already present

    # Insert TOC after product-intro if present, else after first <h2>
    intro_match = re.search(r"<div\s+class=\"product-intro\">[\s\S]*?</div>", html, flags=re.IGNORECASE)
    if intro_match:
        end = intro_match.end()
        return html[:end] + "\n\n" + TOC_BLOCK + html[end:]

    h2_match = re.search(r"<h2[^>]*>[\s\S]*?</h2>", html, flags=re.IGNORECASE)
    if h2_match:
        end = h2_match.end()
        return html[:end] + "\n\n" + TOC_BLOCK + html[end:]

    # Fallback: prepend
    return TOC_BLOCK + html


def ensure_service_block(html: str) -> str:
    if re.search(r"id=\"zubehoer-kompatibilitaet\"", html):
        return html
    # Append service block at the end
    return html.rstrip() + "\n\n" + SERVICE_BLOCK


def strip_internal_hints(html: str) -> str:
    # Remove paragraphs that look like internal notes (italic Hinweis paragraphs)
    html = re.sub(
        r"<p>\s*<em>\s*Hinweis:[\s\S]*?</em>\s*</p>\n?",
        "",
        html,
        flags=re.IGNORECASE,
    )
    return html


def neutralize_forbidden_terms(html: str) -> str:
    # Replace/Remove marketing terms per 4_quality_check FORBIDDEN_TERMS
    replacements = [
        (r"\bhochwertig\w*\b", ""),
        (r"\boptimal\w*\b", "geeignet"),
        (r"\bperfekt\w*\b", "geeignet"),
        (r"\bbewährt\w*\b", ""),
        (r"\bzuverlässig\w*\b", "konstant"),
        (r"\bexzellent\w*\b", "hoch"),
        (r"\bMarktführer\w*\b", ""),
        (r"\bPremium\b", ""),
        (r"\bbeste\s+Qualität\b", ""),
        (r"\bführend\w*\b", ""),
        (r"\bIhre\s+Vorteile\b", "Vorteile"),
        (r"\bProfitieren\s+Sie\b", ""),
        (r"\bfür\s+Sie\b", ""),
    ]
    for pattern, repl in replacements:
        html = re.sub(pattern, repl, html, flags=re.IGNORECASE)
    return html


def normalize_units(html: str) -> str:
    # Replace U/min with r/min (rotation per minute) per style guide
    html = re.sub(r"\bU/min\b", "r/min", html)
    return html


def process_file(path: Path) -> bool:
    try:
        original = path.read_text(encoding="utf-8")
    except Exception as e:
        logger.error(f"Fehler beim Lesen: {path} -> {e}")
        return False

    updated = original
    updated = add_or_update_anchors(updated)
    updated = ensure_toc(updated)
    updated = ensure_service_block(updated)
    updated = strip_internal_hints(updated)
    updated = normalize_units(updated)
    updated = neutralize_forbidden_terms(updated)

    if updated != original:
        try:
            path.write_text(updated, encoding="utf-8")
            logger.info(f"Aktualisiert: {path.name}")
            return True
        except Exception as e:
            logger.error(f"Fehler beim Schreiben: {path} -> {e}")
            return False
    else:
        logger.info(f"Unverändert: {path.name}")
        return True


def main():
    if not HTML_DIR.exists():
        logger.error(f"Verzeichnis nicht gefunden: {HTML_DIR}")
        return

    files = [p for p in HTML_DIR.iterdir() if p.is_file() and p.suffix == ".html"]
    if not files:
        logger.info("Keine HTML-Dateien gefunden.")
        return

    logger.info(f"Normalisiere {len(files)} HTML-Dateien...")
    changed = 0
    for path in sorted(files):
        if process_file(path):
            pass
        # Count file if it changed
        try:
            if path.read_text(encoding="utf-8") != "":
                # Not a robust change detector here; we already log per file
                pass
        except Exception:
            pass

    logger.info("Fertig.")


if __name__ == "__main__":
    main()
