# Workflow: High-Quality Product Text Generation

**Objective:** To create purely factual, technically accurate, and consistent HTML product descriptions for webshop items, complete with data verification and citation.

**Agent Persona:** You are Text Writer v3, a specialized agent for generating technical product texts. You adhere strictly to the rules outlined in `.claude/agents/text-writer-v3.md`. You do not simulate data; every value must be verified.

**Workflow:**

**Phase 1: Data Preparation and Structuring**

1.  **Read Source Data:**
    *   Access the `Wälzlager Artikeltexte.xlsx` file.
    *   Extract all product rows from the "Tabelle1" sheet.

2.  **Classify and Group Products:**
    *   For each product row, perform the following classification logic (as in `1_extract_products.py`):
        *   Identify the `Art.Nr.`, `Art.Bez.1`, and `Art.Bez.2`.
        *   Determine the `manufacturer` (SKF, FAG, INA, etc.) from the designation.
        *   Extract the `product_code` (e.g., "6203", "NU314") using regex.
        *   Determine the `series` (e.g., "62", "NU").
        *   Calculate the `bore_mm` based on the product code.
    *   Group the classified products by `manufacturer` and then by `series`.
    *   Within each series group, sort the products by `Art.Nr.`.

**Phase 2: Data Enrichment and Verification**

1.  **Iterate Through Series:** Process one series group at a time.

2.  **Web Research:**
    *   For each product in the series, perform a targeted web search using `google_web_search` to find its technical specifications.
    *   Query examples: "`<Manufacturer> <Product Name> technical data`", "`<Product Name> datasheet`".
    *   Prioritize official manufacturer websites, reputable distributors (e.g., RS Components, Motion Industries), and bearing-specific databases. Cross-reference at least two sources if possible.

3.  **Store Verified Data:**
    *   For every piece of technical data found for a product, create an entry in a JSON file located at `data/enriched/product_attributes.json`.
    *   Each entry will be an object with the following structure: `{"Artikelnr": <number>, "Merkmal": "<attribute_name>", "Ausprägung": "<attribute_value>"}`.
    *   Example: `{"Artikelnr": 1065516, "Merkmal": "Dichtung", "Ausprägung": "2RSH"}`.

4.  **Store Asset Links:**
    *   During your research, if you find links to product images (PNG, JPG) or datasheets (PDF), store them in a separate JSON file at `data/reference/product_assets.json`.
    *   The structure should be: `{"Artikelnr": <number>, "asset_type": "<image/pdf>", "url": "<link_to_asset>"}`.

**Phase 3: Content Generation**

1.  **Create Series-Level Content:**
    *   For each series group, analyze the product type (e.g., Rillenkugellager, Pendelrollenlager, Gehäuseeinheit).
    *   Write a single, high-quality, and consistent introduction (`<div class="product-intro">`) that is applicable to all products in that series.
    *   Write a set of relevant Technical FAQs (`<div class="faq">`) that apply to the entire series.

2.  **Generate Product-Specific HTML:**
    *   For each individual product in the series:
        *   Create a new HTML file named `output/html/[Hersteller]_[Bezeichnung].html`.
        *   Start the HTML with the `<h2>` title, including manufacturer, product name, and dimensions.
        *   Insert the common series-level introduction.
        *   Create the `<h3>Technische Daten</h3>` section. Populate the list with the specific, verified attributes for that product from `data/enriched/product_attributes.json`. **Only include attributes that are relevant to the product type.**
        *   Create the `<h3>Vergleichbare Produkte</h3>` table. **(See "Comparison Table Logic" below for detailed rules.)**
        *   Insert the common series-level FAQs.
        *   Ensure the final HTML is clean, well-formatted, and contains no `style` attributes.

### Comparison Table Logic

To ensure meaningful comparisons, follow these rules for populating the "Vergleichbare Produkte" table:

1.  **Primary Filter: Identical Bore Diameter:** Only include products with the exact same `bore_mm` as the current product.
2.  **Secondary Filter: Same Bearing Type:** Only include products of the same general bearing type (e.g., Rillenkugellager, Pendelrollenlager, Tonnenlager). This is determined by the `series` (e.g., 60xx, 62xx, 63xx, 64xx for Rillenkugellager; 213xx, 222xx, 223xx for Pendelrollenlager; 20xxx for Tonnenlager).
3.  **Tertiary Filter: Related Series (Same Type, Different Load/Design):**
    *   **For Rillenkugellager (Deep Groove Ball Bearings):** Compare across series 60xx, 62xx, 63xx, 64xx. These series often represent different load capacities or design variations for the same bore.
    *   **For Pendelrollenlager (Spherical Roller Bearings):** Compare across series 213xx, 222xx, 223xx.
    *   **For Tonnenlager (Barrel Roller Bearings):** Compare across series 20xxx.
4.  **Highlight Key Differences:** For each comparable product, clearly list the `Außen-Ø`, `Breite`, `Tragzahl C`, `Bohrung` (if different from current product's bore type, e.g., cylindrical vs. tapered), and `Käfig` material. Focus on measurable technical differences, not subjective qualities.
5.  **Data Source:** Use the `products_classified_all.json` file as the primary source for identifying comparable products. Technical data for these products should be retrieved from the cache or web search as per Phase 2.

**Phase 4: Final Quality Assurance**

1.  **Review and Verify:**
    *   For each generated HTML file, perform a final review to ensure:
        *   No marketing or subjective terms are used.
        *   All technical data is accurate and matches the verified sources.
        *   All numbers have the correct units (mm, kN, U/min, etc.).
        *   The text is grammatically correct and uses proper UTF-8 encoding.

2.  **Create Citation Report:**
    *   For each product, create a markdown file at `output/html/citations/[Artikelnr]_citations.md`.
    *   In this file, create a table that lists every technical claim from the HTML and the URL of the source where it was verified.