# Repository Guidelines

## Scope & Applicability
- Gilt für alle Produkttexte aller Hersteller/Serien (z. B. SKF, FAG/INA, NSK, NTN, SNR, ZEN) und Produktklassen (Lager, Gehäuse, Zubehör, Schmierstoffe).
- Gilt für alle veröffentlichten HTML‑Ausgaben unter `output/html/*.html` und für generierte Inhalte aus Skripten/Orchestrator.
- Einheitliche Regeln: EDM‑Serviceverweis statt Hersteller, keine internen Marker, Fakten/ Zahlen stets gegen `central-cache` geprüft.

## Project Structure & Modules
- Pipeline scripts at root: `1_extract_products.py` → `4_quality_check.py`.
- Core code in `Webshoptexte_Generator/src/`; entrypoint: `Webshoptexte_Generator/orchestrator.py`.
- Tests live in `tests/{unit,integration,fixtures}/` and `Webshoptexte_Generator/tests/{unit,integration}/`.
- Data/outputs: `data/`, `central-cache/`, `output/`, `logs/`; docs and tooling in `docs/`, `docker/`, `scripts/`.

## Build, Test, Develop
- Python 3.12+. Create venv: `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\\Scripts\\activate`).
- Install: `pip install -r Webshoptexte_Generator/requirements.txt`.
- Run orchestrator: `python Webshoptexte_Generator/orchestrator.py`.
- Full pipeline: `python 1_extract_products.py && python 2_enrich_data.py && python 3_generate_texts.py && python 4_quality_check.py`.
- Tests (pytest preferred): `pytest -q`. Coverage- und Testpfade sind in `pyproject.toml` hinterlegt.

## Style & Naming
- Follow PEP 8; max line length 100; mandatory type hints for public APIs.
- Formatting: `black .` and `isort .`; Linting: `flake8`; Type checks: `mypy Webshoptexte_Generator/src`.
- Naming: `snake_case` modules/functions, `PascalCase` classes, tests `test_*.py` mirroring module paths.
- Use `logging` (no `print`); raise explicit exceptions; add concise docstrings.
- Content rule: Veröffentlichtes HTML enthält keine internen Marker/Kommentare (z. B. „(Fallback)“). Service‑/Auswahlhinweise verweisen auf EDM GmbH & Co. KG (info@edm-kassel.de, 0561/4507000), nicht auf Hersteller. FAQ‑Fragen sind in vollständigen, korrekten Sätzen zu formulieren.
 - Content focus: Der Text behandelt primär den konkreten Artikel (SKU) und dessen belegte Eigenschaften. Hinweise auf Varianten/Alternativen sind erlaubt, bleiben jedoch klar als Auswahlkriterien oder Variantenhinweise gekennzeichnet und überschreiben nicht den Fokus auf das aktuelle Produkt.
 - Intro policy: Der Produkt‑Intro beschreibt ausschließlich den konkreten Artikel (Bauart, Dichtung/Abdeckung, typische Eignung). Keine Auslegungs‑/Beratungsinhalte (Passungen, Auswahlregeln) im Intro; solche Hinweise gehören in „Vergleich / Auswahlkriterien“ oder „Technische FAQ“.
 - Public content: Keine Nennung interner Quellen/Begriffe im veröffentlichten Text (z. B. „central‑cache“, Skriptnamen). Diese sind ausschließlich intern. Bei Service-/Auswahlfragen immer EDM als Ansprechpartner nennen (E‑Mail/Telefon), niemals Hersteller.

## Testing Guidelines
- Unit tests in `tests/unit/`; integration in `tests/integration/`; fixtures in `tests/fixtures/`.
- Write edge-case and failure-path tests; avoid network and nondeterminism.
- Example: `pytest tests/unit/test_keyword_researcher.py -q`.
- FAQ-Themenquellen (DE): Google.de (Autosuggest/PAA), Bing (Related), EDM On‑Site/Support sowie deutschsprachige Fachportale (z. B. Konstruktionspraxis, Antriebstechnik, MaschinenMarkt). Inhalte nie kopieren; Fakten kommen ausschließlich aus `central-cache`.
- SOP: Detaillierter Ablauf zur FAQ-Recherche in `docs/guides/FAQ_RESEARCH_SOP.md`.
 - Templates: Nutze `docs/research/_template_faq_notes.md` (Markdown) oder `docs/research/_template_faq.json` für strukturierte Ablage je SKU.

## Commits & PRs
- Conventional Commits: `feat(scraper): add category support`, `fix(excel): handle Umlaut encoding`.
- Branches: `feature/*`, `bugfix/*`, `hotfix/*`, `release/*` (merge via PRs).
- PRs should use `.github/pull_request_template.md`, link issues (`#123`), describe changes/risks, include tests/docs updates, and pass CI (lint, type checks, tests, coverage ≥ 80%).

## Quality Gates & Tooling
- Zentrale Konfiguration: `pyproject.toml` (Black, isort, Flake8, Mypy, Pytest, Coverage).
- Pre-commit: `pip install pre-commit && pre-commit install` (siehe `.pre-commit-config.yaml`); lokal: `pre-commit run -a`.
- Optional: schneller Testlauf als pre-push Hook (konfiguriert in `.pre-commit-config.yaml`).
- Lokale Gate-Checklist: `black . && isort . && flake8 && mypy Webshoptexte_Generator/src && pytest -q`.
 - Data validation: Jede Aussage/Zahl gegen `central-cache` verifizieren. `central-cache` (Herstellerdaten) ist führend; fehlen Werte → weglassen; externe Abweichungen intern notieren, nicht veröffentlichen.

## Security & Config
- Keep secrets in environment variables; provide `.env.example` and never commit `.env`.
- Do not commit large outputs in `output/` or caches in `central-cache/`; ensure `.gitignore` covers them.
