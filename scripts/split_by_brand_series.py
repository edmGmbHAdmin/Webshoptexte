#!/usr/bin/env python3
"""
Splits products_test.csv into manufacturer- and series-specific CSV files.

Logic:
- Input CSV is semicolon-delimited with header like: Art.Nr.;Art.Bez.1;Art.Bez.2
- Manufacturer is inferred from the first token in `Art.Bez.2` but only
  recognized if it matches a known-brand whitelist; otherwise bucket as "Unknown".
- Series is inferred from the first digit sequence in `Art.Bez.1`:
  - If at least 2 digits exist, group by the first two digits, formatted as e.g. 60xx, 62xx, 63xx.
  - If no digits found, bucket into "misc".

Output:
- Schreibt CSVs in denselben Ordner wie die Eingabedatei,
  Dateinamen: `<HERSTELLER>_<SERIE>.csv`.

Usage:
- python scripts/split_by_brand_series.py --input products_test.csv --outdir output/by_manufacturer_series
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from typing import Dict, List

# Known manufacturers (case-insensitive matching); filenames use canonical UPPERCASE label
KNOWN_MANUFACTURERS = {
    'SKF', 'FAG', 'INA', 'SNR', 'NSK', 'NTN', 'NKE', 'IKO', 'EZO', 'KINEX', 'RHP',
    'FSQ', 'HFB', 'KFB', 'NACHI', 'KOYO', 'TIMKEN', 'FERSA', 'SLF', 'ZKL', 'CRAFT',
    'CX', 'MPZ', 'ISB', 'FYH', 'ASAHI', 'GMN', 'BARDEN', 'SMT', 'KBC', 'ZWZ', 'GMB',
}


def detect_encoding(path: str) -> str:
    """Prefer utf-8-sig; fallback to cp1252 if needed."""
    try:
        with open(path, 'r', encoding='utf-8-sig') as f:
            f.read(1024)
        return 'utf-8-sig'
    except UnicodeDecodeError:
        return 'cp1252'


def extract_manufacturer(description: str) -> str:
    """Extract manufacturer from the first token in description (Art.Bez.2).
    - Recognize only known manufacturers; otherwise return 'Unknown'.
    - Do not alter CSV data; only filenames use canonical uppercase brand labels.
    """
    if not description:
        return 'Unknown'
    token = description.strip().split()[0]
    token = re.sub(r"[^A-Za-z0-9]+$", "", token)  # strip trailing punctuation
    norm = token.upper()
    if norm in KNOWN_MANUFACTURERS:
        return norm  # use canonical uppercase brand for filenames/buckets
    return 'Unknown'


def derive_series(model: str) -> str:
    """Derive series label from model (Art.Bez.1).

    - Finds the first run of digits in the model code.
    - If it has >= 2 digits, use first 2 and format as 'NNxx'.
    - Otherwise return 'misc'.
    """
    if not model:
        return 'misc'
    m = re.search(r"(\d{2,})", model)
    if not m:
        return 'misc'
    digits = m.group(1)
    if len(digits) >= 2:
        return f"{digits[:2]}xx"
    return 'misc'


def split_by_manufacturer_and_series(input_path: str, outdir: str | None) -> None:
    enc = detect_encoding(input_path)
    # Determine output directory: same as input if not provided
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        target_dir = outdir
    else:
        target_dir = os.path.dirname(os.path.abspath(input_path)) or '.'

    # manufacturer -> series -> list[row]
    buckets: Dict[str, Dict[str, List[dict]]] = defaultdict(lambda: defaultdict(list))

    with open(input_path, 'r', encoding=enc, newline='') as f:
        # Dialect: semicolon-delimited
        reader = csv.DictReader(f, delimiter=';')
        # Ensure expected columns; proceed as long as Art.Bez.1 and Art.Bez.2 exist
        fieldnames = reader.fieldnames or []
        required = {"Art.Bez.1", "Art.Bez.2"}
        missing = required - set(fieldnames)
        if missing:
            print(
                f"Fehlende Spalten {missing} in CSV. Gefundene Spalten: {fieldnames}",
                file=sys.stderr,
            )
            sys.exit(1)

        rows = list(reader)

    # Bucket rows
    for row in rows:
        manufacturer = extract_manufacturer(row.get('Art.Bez.2', ''))
        series = derive_series(row.get('Art.Bez.1', ''))
        buckets[manufacturer][series].append(row)

    # Write per manufacturer/series files
    for manufacturer, series_map in buckets.items():
        # All files go into target_dir (no subfolders)
        # Preserve original column order if present
        # fall back to all keys seen across rows
        all_fields = set()
        for rows_list in series_map.values():
            for r in rows_list:
                all_fields.update(r.keys())
        field_order = [fn for fn in ['Art.Nr.', 'Art.Bez.1', 'Art.Bez.2'] if fn in all_fields]
        # append any extra fields deterministically
        for extra in sorted(all_fields - set(field_order)):
            field_order.append(extra)

        for series, series_rows in series_map.items():
            # Sort alphabetically if series is known (not 'misc')
            if series != 'misc':
                series_rows = sorted(
                    series_rows,
                    key=lambda r: (r.get('Art.Bez.1', '') or '').lower(),
                )

            filename = f"{manufacturer}_{series}.csv"
            out_path = os.path.join(target_dir, filename)
            with open(out_path, 'w', encoding='utf-8', newline='') as out_f:
                writer = csv.DictWriter(out_f, fieldnames=field_order, delimiter=';')
                writer.writeheader()
                for r in series_rows:
                    writer.writerow({k: r.get(k, '') for k in field_order})

    print(
        f"Fertig. Dateien neben der Eingabedatei als '<HERSTELLER>_<SERIE>.csv' erstellt.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Split CSV by manufacturer and series")
    ap.add_argument(
        "--input",
        default="products_test.csv",
        help="Pfad zur Eingabedatei (CSV, ';'-getrennt)",
    )
    ap.add_argument(
        "--outdir",
        default=None,
        help="Optionales Ausgabeverzeichnis (Standard: gleicher Ordner wie Eingabe)",
    )
    args = ap.parse_args()

    split_by_manufacturer_and_series(args.input, args.outdir)


if __name__ == "__main__":
    main()
