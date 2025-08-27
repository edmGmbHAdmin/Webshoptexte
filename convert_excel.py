

import pandas as pd
import json
import sys

try:
    df = pd.read_excel("Wälzlager Artikeltexte.xlsx", sheet_name="Tabelle1", engine="openpyxl")
    # Convert to JSON, orient='records' gives a list of dicts, which is what I need.
    json_output = df.to_json(orient='records', indent=4, force_ascii=False)
    print(json_output)
except FileNotFoundError:
    print("ERROR: File not found.", file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(f"ERROR: {e}", file=sys.stderr)
    sys.exit(1)
