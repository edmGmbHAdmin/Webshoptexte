# Webshoptexte – Produkt-HTML Autorierungsauftrag

Dieser Leitfaden definiert verbindlich, wie veröffentlichte Produkt-HTML-Texte im Ordner `output/html/` zu verfassen sind. Er ist mit den vorhandenen Skripten (z. B. `scripts/generate_verified_html.py`, `scripts/generate_from_csv_skf_63xx.py`, `scripts/normalize_html_outputs.py`) und den internen SOPs abgestimmt.

## Zweck & Geltungsbereich
- Gilt für alle Hersteller/Serien (SKF, FAG/INA, NSK, NTN, SNR, ZEN, …) und Produktklassen (Lager, Gehäuse, Zubehör, Schmierstoffe).
- Gilt für alle veröffentlichten HTML-Ausgaben unter `output/html/*.html` und für generierte Inhalte aus Skripten/Orchestrator.
- Einheitliche Regeln: Keine internen Marker/Quellen im HTML, Zahlen/Fakten ausschließlich aus `central-cache` (fehlen Werte → weglassen), Service-/Auswahlhinweise verweisen immer auf EDM GmbH & Co. KG.

## Dateiablage & Benennung
- Speicherort: `output/html/`.
- Dateiname: `{Hersteller}_{Bezeichnung}.html` (Sonderzeichen werden neutralisiert). Beispiel: `SKF_6205-2RSH.html`.

## Verbindliche HTML-Struktur
Die folgende Struktur ist Pflicht. Anker-IDs und Reihenfolge sind fix, da sie von Normalisierung/QA verwendet werden.

1) Titel
- Tag: `<h2>`
- Format: `"{Hersteller} {Bezeichnung} – Rillenkugellager d×D×B mm"`, wenn Abmessungen vorhanden, sonst `"{Hersteller} {Bezeichnung}"`.

2) Produkt‑Intro
- Tag: `<div class="product-intro">…</div>`
- Inhalt: 2–4 kurze, sachliche Sätze zur konkreten Ausführung (Bauart, Abdichtung/Abdeckung, typische Eignung). Keine Auswahl-/Auslegungsregeln hier.

3) Inhaltsverzeichnis
- Direkt nach dem Intro einfügen.
- Struktur (exakt):
  ```html
  <h3>Inhaltsverzeichnis</h3>
  <ul>
    <li><a href="#technische-daten">Technische Daten</a></li>
    <li><a href="#anwendungsbereiche">Anwendungsbereiche</a></li>
    <li><a href="#vergleichbare-produkte">Vergleich / Auswahlkriterien</a></li>
    <li><a href="#technische-faq">Technische FAQ</a></li>
    <li><a href="#zubehoer-kompatibilitaet">Zubehör & Kompatibilität</a></li>
  </ul>
  ```

4) Technische Daten
- Überschrift: `<h3 id="technische-daten">Technische Daten</h3>`
- Liste: `<ul>…</ul>` mit Einträgen, soweit im `central-cache` vorhanden:
  - Abmessungen: `d=… mm × D=… mm × B=… mm`
  - Abdichtung/Abdeckung: z. B. „Beidseitige, kontaktierende Dichtungen (2RS)“ oder „Beidseitige Deckscheiben (2Z)“
  - Lagerluft: z. B. `CN`, `C3` (nur wenn im Cache ableitbar)
  - Tragzahlen: `C=… kN, C₀=… kN`
  - Drehzahlen: `Referenz=… r/min, Grenz=… r/min` (falls beide/teilweise vorhanden)
  - Gewicht, Käfig, weitere Hauptmerkmale (nur belegte Werte)

5) Anwendungsbereiche
- Überschrift: `<h3 id="anwendungsbereiche">Anwendungsbereiche</h3>`
- Kurzliste mit typischen Einsatzfeldern (3–5 Punkte), sachlich und generisch (z. B. Elektromotoren, Pumpen, allgemeiner Maschinenbau).

6) Vergleich / Auswahlkriterien
- Überschrift: `<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>`
- Einleitungssatz: `Vergleichbare Ausführungen (gleiche Bohrung X mm) unterscheiden sich in Außen-Ø, Breite, Tragzahl und zulässiger Drehzahl.` (X aus Produktbohrung, falls verfügbar)
- Tabelle:
  ```html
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
      … Zeilen zu Varianten mit gleicher Bohrung …
    </tbody>
  </table>
  ```
- Inhalte ausschließlich aus `central-cache` ableiten. Wenn keine Kandidaten, eine Zeile mit `colspan="5"` und Hinweis „Keine direkten Vergleichsprodukte mit identischer Bohrung gefunden.“

7) Technische FAQ
- Überschrift: `<h3 id="technische-faq">Technische FAQ</h3>`
- Container: `<div class="faq">…</div>`
- 3–5 Fragen als vollständige Sätze; Antworten neutral und nur mit Daten aus `central-cache` (keine Hersteller‑Werbung). Themenquellen: Google.de (Autosuggest/PAA), Bing (Related), EDM On‑Site/Support, deutschsprachige Fachportale. Inhalte niemals kopieren – nur Themen/Fragen ableiten.

8) Zubehör & Kompatibilität
- Überschrift: `<h3 id="zubehoer-kompatibilitaet">Zubehör & Kompatibilität</h3>`
- Standardtext mit EDM‑Servicehinweis:
  ```html
  <p>Hinweise zu passendem Zubehör wie Wellendichtringen, Montagehilfen oder Abziehern sind anwendungsspezifisch. Bei Auswahl- oder Kompatibilitätsfragen unterstützt Sie die EDM GmbH &amp; Co. KG: <a href="mailto:info@edm-kassel.de">info@edm-kassel.de</a>, Tel. 0561/4507000.</p>
  ```

## Stil-, Daten- und Formatregeln
- Fokus auf das konkrete Produkt (SKU). Variantenhinweise sind erlaubt, überlagern aber nicht den Fokus.
- Keine internen Marker/Kommentare im veröffentlichten HTML (z. B. „(Fallback)“, Debug‑Hinweise, Skriptnamen, „central‑cache“).
- Ansprechpartner bei Service-/Auswahlfragen: immer EDM (E‑Mail/Telefon), niemals Hersteller.
- Zahlen/Einheiten:
  - Deutschformat: Tausendertrennungen mit schmalem Leerzeichen, Dezimaltrennzeichen „,“.
  - `mm` ohne Nachkommastellen, `kN` mit 0–2 Dezimalstellen gemäß Quelle, Drehzahl als `r/min`.
  - Nur veröffentlichen, was im `central-cache` belegbar ist; fehlende Werte auslassen.
- Tonalität: Sachlich, neutral, B2B‑geeignet; keine Superlative/Marketingphrasen. Vermeide u. a.: „hochwertig“, „perfekt“, „führend“, „Premium“, „Profitieren Sie …“.
- HTML: Kein Inline‑CSS/`style`, saubere Tags/Listen/Tabellen, valide Struktur.

## Vergleichslogik (Kandidaten)
- Vergleichsprodukte teilen die gleiche Bohrung und gehören zur passenden Serienfamilie (z. B. 60/62/63/64‑Reihe für Rillenkugellager).
- Tabellenspalten füllen mit Werten aus `central-cache` (D, B, C, Drehzahl). Fehlt ein Wert → „—“.

## Validierung & Normalisierung
- Nach Erstellung lokale Normalisierung ausführen: `python scripts/normalize_html_outputs.py` (setzt Anker/TOC, vereinheitlicht Überschriften, entfernt interne Hinweise, normiert Einheiten/Begriffe).
- Inhalte müssen die lokalen Qualitätsregeln erfüllen (keine internen Marker, neutrale Sprache, korrekte Anker, gültige Zahlenformate).

## Recherche- und Arbeitsnotizen (intern)
- FAQ‑Recherche gemäß SOP: `docs/guides/FAQ_RESEARCH_SOP.md`.
- Templates für Notizen pro SKU: `docs/research/_template_faq_notes.md` oder `docs/research/_template_faq.json`.
- Interne Notizen verbleiben unter `docs/research/` und werden nicht in HTML veröffentlicht.

## Setup & Entwicklung (Kurz)
- Python 3.12+, virtuelles Env: `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\Scripts\activate`).
- Abhängigkeiten: `pip install -r Webshoptexte_Generator/requirements.txt`.
- Orchestrator (falls genutzt): `python Webshoptexte_Generator/orchestrator.py`.
- Nützliche Generatoren: `scripts/generate_verified_html.py`, `scripts/generate_from_csv_skf_63xx.py`, Normalisierung: `scripts/normalize_html_outputs.py`.

## Minimalbeispiel (Skeleton)
```html
<h2>SKF 6205-2RSH – Rillenkugellager 25x52x15 mm</h2>

<div class="product-intro">
  <p>Einreihiges Rillenkugellager der 62xx‑Reihe.</p>
  <p>Beidseitige, kontaktierende Dichtungen (2RS); geeignet für radiale sowie axiale Lastanteile.</p>
</div>

<h3>Inhaltsverzeichnis</h3>
<ul>
  <li><a href="#technische-daten">Technische Daten</a></li>
  <li><a href="#anwendungsbereiche">Anwendungsbereiche</a></li>
  <li><a href="#vergleichbare-produkte">Vergleich / Auswahlkriterien</a></li>
  <li><a href="#technische-faq">Technische FAQ</a></li>
  <li><a href="#zubehoer-kompatibilitaet">Zubehör & Kompatibilität</a></li>
  </ul>

<h3 id="technische-daten">Technische Daten</h3>
<ul>
  <li><strong>Abmessungen:</strong> d=25 mm × D=52 mm × B=15 mm</li>
  <li><strong>Abdichtung/Abdeckung:</strong> Beidseitige, kontaktierende Dichtungen</li>
  <li><strong>Tragzahlen:</strong> C=19,50 kN, C₀=11,20 kN</li>
  <li><strong>Drehzahlen:</strong> Referenz=13 000 r/min, Grenz=9 500 r/min</li>
  <li><strong>Lagerluft:</strong> C3</li>
</ul>

<h3 id="anwendungsbereiche">Anwendungsbereiche</h3>
<ul>
  <li>Elektromotoren</li>
  <li>Getriebe und Pumpen</li>
  <li>Allgemeiner Maschinenbau</li>
</ul>

<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>
<p>Vergleichbare Ausführungen (gleiche Bohrung 25 mm) unterscheiden sich in Außen-Ø, Breite, Tragzahl und zulässiger Drehzahl.</p>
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
    <tr><td>SKF 6205-2Z</td><td>52 mm</td><td>15 mm</td><td>19,50 kN</td><td>10 000 r/min</td></tr>
  </tbody>
  </table>

<h3 id="technische-faq">Technische FAQ</h3>
<div class="faq">
  <h4>Welche Bauform hat dieses Lager?</h4>
  <p>Einreihiges Rillenkugellager, ausgelegt für radiale und begrenzte axiale Lasten.</p>
  <h4>Was bedeuten 2RS1/2RSH bzw. 2Z?</h4>
  <p>2RS1/2RSH kennzeichnet beidseitige, kontaktierende Dichtungen. 2Z steht für berührungsfreie Deckscheiben.</p>
</div>

<h3 id="zubehoer-kompatibilitaet">Zubehör & Kompatibilität</h3>
<p>Hinweise zu passendem Zubehör wie Wellendichtringen, Montagehilfen oder Abziehern sind anwendungsspezifisch. Bei Auswahl- oder Kompatibilitätsfragen unterstützt Sie die EDM GmbH &amp; Co. KG: <a href="mailto:info@edm-kassel.de">info@edm-kassel.de</a>, Tel. 0561/4507000.</p>
```

