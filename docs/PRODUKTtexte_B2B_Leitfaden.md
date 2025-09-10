# Leitfaden: Neutrale B2B‑Produkttexte für Lagertechnik (HTML)

Ziel: Reproduzierbare, faktenbasierte, suchintenten‑nahe Produkttexte in konsistenter Struktur für Einkäufer und Instandhalter. Dieses Dokument ist die alleinige Referenz für Erstellung und Qualitätssicherung.

## Geltungsbereich
- Für alle Artikel/Produkte und Hersteller (z. B. SKF, FAG/INA, NSK, NTN, SNR, ZEN) sowie alle Produktklassen (Lager, Gehäuse, Zubehör, Schmierstoffe).
- Gilt für sämtliche veröffentlichten HTML‑Texte (z. B. `output/html/*.html`) unabhängig von der Generierungsquelle (Skripte/Orchestrator).
- Einheitliche Regeln: EDM‑Serviceverweis (statt Hersteller), keine internen Marker, Fakten/Zahlen ausschließlich aus `central-cache`.

## 1) Quellen & Prinzipien
- Single Source of Truth: `central-cache/` (z. B. `central-cache/skf/api/*.json`). Nur dort belegte Daten verwenden.
- Keine Annahmen/Schätzungen. Unbekanntes weglassen oder neutral erklären (ohne Zahlen).
- Ton: neutral, technisch, B2B. Keine CTA, keine Superlative, keine Anrede.
- Encoding/HTML: UTF‑8, keine Inline‑Styles (`style=`), sauber eingerücktes HTML.
- Einheiten: SI, konsistent (z. B. „20 000 r/min“, „13,5 kN“). Komma für Dezimal in Fließtext/Listen.
- Fallback‑Recherche (erlaubt): Wenn `central-cache` ein belegbares Detail zum konkreten Produkt nicht enthält, ist eine gezielte Recherche auf Herstellerseiten (z. B. SKF/FAG/NSK) zulässig. Nur harte Fakten übernehmen; keine Werbetexte kopieren.
- Keine internen Marker/Kommentare im veröffentlichten Text: Begriffe wie „(Fallback)“, „(Variante B)“ usw. dürfen nie im HTML erscheinen.
- Verweise im Text auf EDM GmbH & Co. KG als Ansprechpartner für Service/Teileauswahl (Kontakt: info@edm-kassel.de, 0561/4507000); keine Hersteller‑Verweise im veröffentlichten Text.
- Fokus: Der Text behandelt vorrangig den aktuellen Artikel (SKU). Hinweise auf Varianten/Alternativen sind erlaubt, müssen als Auswahlkriterien oder Variantenhinweise klar erkennbar sein und den Produktfokus nicht verwässern.
- Validierungspflicht: Jede Aussage und jede Zahl ist vor Veröffentlichung gegen den `central-cache` zu prüfen. Die Daten im `central-cache` stammen vom Hersteller und gelten als korrekt. Fehlen Werte → weglassen; bei externen Abweichungen hat `central-cache` Vorrang (Abweichung intern dokumentieren, nicht veröffentlichen).
 - Veröffentlichte Texte dürfen interne Quellen/Begriffe nie nennen (z. B. „central‑cache“, Skriptnamen). Diese sind ausschließlich für die interne Validierung bestimmt.

## 2) HTML‑Grundstruktur (Template)
```html
<h2>[Hersteller] [Bezeichnung] — [d] × [D] × [B] mm</h2>
<div class="product-intro">
<p>[Satz 1: Lagerart + Reihe + Abdichtung/Abdeckung (Prinzip)]</p>
<p>[Satz 2: Schutzwirkung / Funktionsprinzip in Worten (ohne Zahlen)]</p>
<p>[Satz 3: Schmierung/Nachschmierung, falls belegbar]</p>
<p>[Satz 4: Lastaufnahme-Prinzip und typische Nutzungsklasse]</p>
<p>[Satz 5: Produktspezifischer Zusatz (z. B. werksseitig gefettet/wartungsarm). Keine Auslegungs‑/Beratungshinweise im Intro.]</p>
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
<li><strong>Abmessungen:</strong> d=[mm] × D=[mm] × B=[mm]</li>
<li><strong>Abdichtung/Abdeckung:</strong> [2RS1/2RSL/2Z/ohne – mit Kurzbeschreibung]</li>
<li><strong>Lagerluft:</strong> [CN/C3/C4/C5]</li>
<li><strong>Tragzahlen:</strong> C=[kN], C₀=[kN]</li>
<li><strong>Drehzahlen:</strong> Referenz=[r/min], Grenz=[r/min] (nur wenn belegt)</li>
<li><strong>Temperatur:</strong> [max. °C] (nur wenn belegt)</li>
<li><strong>Gewicht:</strong> [kg]</li>
<li><strong>Käfig/Werkstoff/Besonderheiten:</strong> [falls belegt, z. B. VA‑Ausführung/Festschmierstoff]</li>
```

<h3 id="anwendungsbereiche">Anwendungsbereiche</h3>
<ul>
<li>[Einsatzfeld 1, z. B. Elektromotoren/Getriebe/Pumpen]</li>
<li>[Einsatzfeld 2, z. B. staub-/feuchte Umgebung]</li>
<li>[Einsatzfeld 3, z. B. Hochtemperatur bis X °C – nur wenn belegt]</li>
</ul>

<h3 id="vergleichbare-produkte">Vergleich / Auswahlkriterien</h3>
<!-- Variante A: Vergleichstabelle (wenn Cache‑Treffer mit gleicher Bohrung/gleichem Hauptmaß vorhanden) -->
<p>[Einleitung in 1–2 Sätzen: Reihen mit gleicher Bohrung unterscheiden sich in Außen‑Ø/Breite/Tragzahl und teils Drehzahl.]</p>
<table>
<thead>
<tr>
<th>Bezeichnung</th>
<th>Außen-Ø (mm)</th>
<th>Breite (mm)</th>
<th>Tragzahl C (kN)</th>
<th>Drehzahl (r/min)</th>
</tr>
<thead>
<tbody>
<!-- bis zu 3–4 Zeilen, nur gleiche Bohrung & gleiche Lagerart; unbekannt → „—“ -->
</tbody>
</table>

<!-- Variante B: Auswahlkriterien (intern; Hinweis nicht ins HTML übernehmen) -->
<p>[Kurzvariante, 2 Sätze: Dichtung/Abdeckung je nach Staub/Feuchte & Drehzahl; Lagerluft (CN/C3) je nach Passung/Temperatur; VA‑Ausführungen bei erhöhter Temperatur.]</p>

<h3 id="technische-faq">Technische FAQ</h3>
<div class="faq">
<h4>[2RS1 vs. 2Z vs. 2RSL – wann einsetzen?]</h4>
<p>[Prinzipienvergleich ohne Zahlen, Zweckbezogenheit: Dichtwirkung ↔ Reibung.]</p>
<h4>[CN oder C3 – wann welches Lagerspiel?]</h4>
<p>[Kriteriensatz: Temperaturausdehnung, feste Passungen.]</p>
<h4>[Nachschmierung oder wartungsarm?]</h4>
<p>[Werksfett/Nachschmierung nur wenn belegt; sonst neutral.]</p>
<h4>[Alternative bei höherer Drehzahl?]</h4>
<p>[2Z berührungsfrei vs. kontaktierende Dichtungen, abhängig von Umgebung.]</p>
<h4>[Montage-/Passungshinweis]</h4>
<p>[Ring mit Presssitz einpressen; Dichtlippen nicht entfetten.]</p>
</div>

Pflicht: Formuliere FAQ‑Fragen als klare, vollständige Sätze in korrektem Deutsch (z. B. „Wann wird CN und wann C3 verwendet?“ statt Stichwörtern).

<h3 id="zubehoer-kompatibilitaet">Zubehör & Kompatibilität</h3>
<ul>
<li>[Dichtungssätze zur Reihe, z. B. TSN‑Bezeichnungen, nur wenn im Cache belegt]</li>
<li>[Spann‑/Abziehhülsen (H/AH‑Reihe), nur wenn im Cache belegt]</li>
<li>[Stabilisierungs‑/Festringe (FRB‑Reihe), nur wenn im Cache belegt]</li>
</ul>
<p>Regel: Nur konkrete Zubehör‑Bezeichnungen aufführen, wenn sie im `central-cache` für das Umfeld des Produkts vorhanden sind; keine generischen Sammelhinweise. Ergänze darunter 2–3 Sätze Auswahlkriterien (z. B. Dichtung nach Gehäusegröße/Umgebung, Hülse nach Lagerbohrung/Wellenmaß, FRB nach Sitzgeometrie) und verweise auf die Service‑Hinweise der EDM GmbH &amp; Co. KG (info@edm-kassel.de, 0561/4507000). Wenn keine belegbaren Zubehör‑Teile vorliegen, nur die Auswahlhinweise schreiben.</p>
```

## 3) Vergleichslogik (Serien & Fallback)
- Nur gleiche Lagerart (z. B. Rillenkugellager ↔ Rillenkugellager), kein Mix mit Kegel-/Pendelrollenlagern.
- Nur identische Bohrung d (bei Lagern) bzw. identische Hauptmaße/gleiche Funktion (bei Gehäusen/Zubehör).
- Rillenkugellager‑Heuristik (falls im Cache vorhanden):
  - 60xx: schlank; 62xx: Standard; 63xx/64xx: größerer Außen‑Ø/Breite → höhere Tragzahlen, tendenziell niedrigere Grenzdrehzahlen.
  - Beispiel d=20 mm: 6004, 6204, 6304, 6404.
- Sondergrößen (z. B. 62/22): Serien nur aufnehmen, wenn im Cache für exakt diese Bohrung vorhanden.
- Fallback: Wenn kein serieller Vergleich möglich → Tabelle weglassen und stattdessen „Auswahlkriterien“ (2 Sätze) einfügen.

### 3.1) Gehäuse (z. B. SNL, SNV, Y‑Gehäuse)
- Vergleich nur innerhalb gleicher Gehäusereihe und Funktion (Stehlagergehäuse ↔ Stehlagergehäuse), gleiche Wellen-/Lagerzuordnung.
- Wenn keine belastbaren Alternativen im Cache: Tabelle weglassen; stattdessen „Auswahlkriterien“ mit Dichtungsauswahl, Wellenmaß/Spannhülse, Umgebung (Staub/Feuchte/Temperatur).

### 3.2) Zubehör (Ringe, Dichtungen, Spannhülsen)
- Vergleich nur mit funktional identischen Teilen (z. B. Festring ↔ Festring) und gleichen Hauptmaßen.
- Ohne belastbare Alternativen: „Auswahlkriterien“ (z. B. Maß/Material/Kompatibilität) statt Tabelle.

## 4) Suffix‑Regeln (Begriffs‑Ebene, ohne Zahlen)
- 2RS1: beidseitige, kontaktierende Dichtung → höhere Dichtwirkung, höhere Reibung.
- 2RSL: reibungsarme Dichtung, zwischen 2RS1 und 2Z.
- 2Z: beidseitige berührungsfreie Deckscheiben (Shields) → geringe Reibung, Partikelabschirmung.
- C3/C4/C5: erhöhte radiale Lagerluft vs. CN; Einsatz bei Temperaturausdehnung/festen Passungen.
- VA201/VA208: Hochtemperatur‑Ausführungen mit Festschmierstoff und größerer Lagerluft (nur nennen, wenn der konkrete Artikel im Cache diese Ausführung hat).

Hinweis für andere Hersteller (FAG/NSK/NTN/SNR/…): Gleiches Prinzip – Bezeichnungen können abweichen (z. B. 2RSR bei FAG ≈ 2RS1 bei SKF). Nur nennen, wenn der konkrete Artikel die Kennzeichnung im Cache trägt.

## 5) Suchintenten‑nahe FAQ (Pflicht‑Workflow)
- Ziel: Fragen verwenden, die Nutzer real suchen; Antworten neutral, faktenbasiert.
- Pflichtschritte für jede SKU:
  1. SERP‑Autosuggest (Deutsch) abfragen zu Kernbegriffen:
     - Suffix/Prinzip: `2rs1 vs 2z`, `2rsl dichtung`, `lagerluft cn c3`.
     - Produktbezug: `[Bezeichnung] lager`, `[Reihe] [Bohrung]`, Gehäuse/Zubehör: `snl [nummer] gehäuse`, `festring frb`.
  2. „People also ask“ (falls verfügbar) sichten und Themen übernehmen (keine Inhalte kopieren).
  3. FAQ‑Fragen daraus ableiten und präzise formulieren.
  4. Antworten ausschließlich mit Aussagen aus `central-cache` und allgemein anerkannten Prinzipien (z. B. Dichtungsprinzip, Passungsgrundsatz). Keine Zahlen ohne Cache‑Beleg.
  5. Bei Lücken gezielte Hersteller‑Recherche (offizielle Seiten/Datenblätter) als Fallback; nur harte Fakten übernehmen, keine Werbetexte.

Empfohlene Quellen für FAQ‑Fragen (Deutsch)
- Google.de: Autosuggest und „People also ask“ mit deutschsprachigen Queries (Produktbezeichnung, Suffixe, Funktionsbegriffe).
- Bing.com: Autosuggest/Related Questions als zweite Quelle zur Validierung der Themen.
- EDM‑Kanäle: On‑Site‑Suche und Support‑/Sales‑Rückmeldungen (häufige Kundenfragen priorisieren).
- Fachportale (deutschsprachig): Konstruktions‑/Instandhaltungs‑Portale und Fachmedien (z. B. Konstruktionspraxis, Antriebstechnik, MaschinenMarkt). Nur zur Themenfindung, keine Inhalte übernehmen.
- Herstellerseiten: Nur zur Begriffsklärung/Terminologie. Keine Hersteller‑Verweise im veröffentlichten Text; Inhalte nicht kopieren.

Ausschluss: Konsumenten‑Q&A‑Seiten und nicht‑fachliche Foren meiden (geringe Relevanz für B2B‑Zielgruppe).

## 6) Qualitätskontrolle (Checkliste)
- Startet der Text mit `<h2>` und enthält ein Inhaltsverzeichnis mit vier Ankern?
- Keine Marketingbegriffe/CTA, keine Inline‑Styles, UTF‑8 korrekt (keine „Ã¼/Ã¶/Ã¤/ÃŸ“).
- Jede Zahl mit Einheit, nur aus `central-cache` entnommen.
- Vergleich nur bei gleicher Lagerart & identischer Bohrung; sonst „Auswahlkriterien“ statt Tabelle.
- FAQ liefert Mehrwert (keine Wiederholung der „Technische Daten“), suchintenten‑nah formuliert.
 - Alle Aussagen/Zahlen gegen `central-cache` geprüft; nichts geraten/hochgerechnet.

## 7) Beispiele (komprimiert)
### 7.1) Rillenkugellager: 62/22‑2RS1
Siehe `output/html/SKF_62-22-2RS1.html` als Referenz für:
- erweitertes Intro (5 Sätze, ohne Zahlenwiederholung),
- „Auswahlkriterien“ statt leere Vergleichstabelle,
- intent‑basierte FAQ ohne unbelegte Zahlen.

### 7.2) Lagergehäuse: SNL 519-616
Siehe `output/html/SKF_SNL_519-616.html` als Referenz für:
- Gehäuse‑spezifische „Technische Daten“ (Bauform, Montageart, Gewicht),
- „Auswahlkriterien“ statt Vergleichstabelle,
- FAQ mit Funktions-/Kompatibilitätsfragen (ohne erfundene Maße),
- Block „Zubehör & Kompatibilität“: Komponentenklassen (Spannhülse, Dichtungen zur Reihe, FRB‑Ringe, Schmierkomponenten) ohne konkrete Teilenummern, sofern nicht im Cache belegt.

---

Hinweis: Für andere Hersteller/Serien identische Regeln anwenden. Bei fehlenden Cache‑Werten gilt konsequent „weglassen statt raten“.
