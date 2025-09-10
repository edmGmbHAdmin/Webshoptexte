import json
import os
import re
import shutil

ATTR_PATH = os.path.join('data', 'enriched', 'product_attributes.json')
CLASSIFIED_ALL_PATH = os.path.join('data', 'processed', 'products_classified_all.json')
HTML_DIR = os.path.join('output', 'html')
CITATIONS_DIR = os.path.join(HTML_DIR, 'citations')


def load_mapping():
    mapping = {}

    # 1) Primary: attributes file (explicit Hersteller + Bezeichnung)
    if os.path.exists(ATTR_PATH):
        with open(ATTR_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        by_id = {}
        for entry in data:
            aid = entry.get('Artikelnr')
            if aid is None:
                continue
            by_id.setdefault(aid, {})
            merk = entry.get('Merkmal')
            val = entry.get('Ausprägung')
            if merk == 'Hersteller':
                by_id[aid]['manufacturer'] = str(val).strip()
            elif merk == 'Bezeichnung':
                by_id[aid]['designation'] = str(val).strip()
        for aid, obj in by_id.items():
            m = obj.get('manufacturer')
            d = obj.get('designation')
            if m and d:
                safe_m = re.sub(r"[^A-Za-z0-9._+-]", "_", m)
                safe_d = re.sub(r"[^A-Za-z0-9._+-]", "_", d)
                mapping[str(aid)] = f"{safe_m}_{safe_d}"

    # 2) Fallback: products_classified_all.json (manufacturer + Art.Bez.1)
    if os.path.exists(CLASSIFIED_ALL_PATH):
        try:
            with open(CLASSIFIED_ALL_PATH, 'r', encoding='utf-8') as f:
                rows = json.load(f)
        except Exception:
            rows = []
        for row in rows:
            aid = row.get('article_number')
            m = row.get('manufacturer')
            # Prefer source_row.Art.Bez.1 as the clean designation when present
            src = row.get('source_row') or {}
            d = src.get('Art.Bez.1') or row.get('product_code') or None
            if aid is None or not m or not d:
                continue
            safe_m = re.sub(r"[^A-Za-z0-9._+-]", "_", str(m))
            safe_d = re.sub(r"[^A-Za-z0-9._+-]", "_", str(d))
            mapping.setdefault(str(aid), f"{safe_m}_{safe_d}")

    return mapping


def maybe_rename(src_path, dst_path):
    if os.path.abspath(src_path) == os.path.abspath(dst_path):
        return 'skip-same'
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    if os.path.exists(dst_path):
        # If destination exists, prefer destination and remove source to avoid duplicates
        try:
            os.remove(src_path)
            return 'removed-duplicate'
        except Exception:
            return 'exists'
    else:
        shutil.move(src_path, dst_path)
        return 'renamed'


def main():
    mapping = load_mapping()
    # Build reverse index from designation -> manufacturer using mapping values like MFG_Designation
    designation_to_mfg = {}
    known_mfgs = set()
    for target in mapping.values():
        if '_' in target:
            mfg, des = target.split('_', 1)
            known_mfgs.add(mfg)
            designation_to_mfg.setdefault(des, mfg)
    numeric_html = []
    for name in os.listdir(HTML_DIR):
        if not name.lower().endswith('.html'):
            continue
        m = re.fullmatch(r"(\d+)\.html", name)
        if m:
            numeric_html.append(name)

    actions = []
    for name in sorted(numeric_html):
        aid = name[:-5]
        src = os.path.join(HTML_DIR, name)
        target_base = mapping.get(aid)
        if not target_base:
            actions.append((name, 'no-mapping'))
            continue
        dst = os.path.join(HTML_DIR, f"{target_base}.html")
        res = maybe_rename(src, dst)
        actions.append((name, res, os.path.basename(dst)))

        # Handle citations
        cit_src = os.path.join(CITATIONS_DIR, f"{aid}_citations.md")
        if os.path.exists(cit_src):
            cit_dst = os.path.join(CITATIONS_DIR, f"{target_base}_citations.md")
            cit_res = maybe_rename(cit_src, cit_dst)
            actions.append((f"cit:{aid}_citations.md", cit_res, os.path.basename(cit_dst)))

    # Second pass: rename standalone numeric citation files even if no html exists
    if os.path.isdir(CITATIONS_DIR):
        for name in sorted(os.listdir(CITATIONS_DIR)):
            m = re.fullmatch(r"(\d+)_citations\.md", name)
            if not m:
                continue
            aid = m.group(1)
            target_base = mapping.get(aid)
            if not target_base:
                continue
            cit_src = os.path.join(CITATIONS_DIR, name)
            cit_dst = os.path.join(CITATIONS_DIR, f"{target_base}_citations.md")
            cit_res = maybe_rename(cit_src, cit_dst)
            actions.append((f"cit:{name}", cit_res, os.path.basename(cit_dst)))

    # Third pass: normalize legacy generic HTML like "6203-2RSH.html" -> "SKF_6203-2RSH.html"
    for name in sorted(os.listdir(HTML_DIR)):
        if not name.lower().endswith('.html'):
            continue
        base = name[:-5]
        # Skip already manufacturer-prefixed files (base starts with known manufacturer + '_')
        if any(base.startswith(m + '_') for m in known_mfgs):
            continue
        # Skip numeric (handled above)
        if re.fullmatch(r"\d+", base):
            continue
        # If we have a known manufacturer for this designation, rename or dedupe
        mfg = designation_to_mfg.get(base)
        if not mfg:
            continue
        src = os.path.join(HTML_DIR, name)
        dst_base = f"{mfg}_{base}"
        dst = os.path.join(HTML_DIR, f"{dst_base}.html")
        res = maybe_rename(src, dst)
        actions.append((name, res, os.path.basename(dst)))

    # Print summary
    for item in actions:
        print(" :: ", *item)


if __name__ == '__main__':
    main()
