# scripts/parse_kaggle_phishing.py
"""
Parser for 'Web Page Phishing Detection Dataset' (Kaggle by shashwatwork).
Converts Kaggle dataset(s) under:
    ml/data/raw/kaggle/
into a single normalized CSV:
    ml/data/raw/kaggle_parsed.csv

Output format:
    url,label
Where:
    label = 1 → phishing
    label = 0 → benign

Run with:
    python scripts/parse_kaggle_phishing.py
"""

import os
import csv
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(__file__))
KAGGLE_DIR = os.path.join(ROOT, "ml", "data", "raw", "kaggle")
OUT_CSV = os.path.join(ROOT, "ml", "data", "raw", "kaggle_parsed.csv")

# Common name variants found in Kaggle URL datasets:
PREFERRED_COLS = ["url", "URL", "Url", "link", "Link", "webpage", "domain", "Domain", "Page"]
PREFERRED_LABELS = ["label", "Label", "class", "Class", "is_phishing", "status", "Result", "Category", "Type"]


def find_csv_files():
    files = []
    for fn in os.listdir(KAGGLE_DIR):
        if fn.lower().endswith(".csv"):
            files.append(os.path.join(KAGGLE_DIR, fn))
    return files


def extract_from_df(df):
    url_col = None
    label_col = None

    # Try preferred URL columns
    for c in df.columns:
        if c in PREFERRED_COLS:
            url_col = c
            break

    # Try preferred label columns
    for c in df.columns:
        if c in PREFERRED_LABELS:
            label_col = c
            break

    # Fallback URL guess: any column with "http" in samples
    if url_col is None:
        for c in df.columns:
            if df[c].dtype == object:
                sample = df[c].astype(str).dropna().head(20).tolist()
                if any("http" in s for s in sample):
                    url_col = c
                    break

    if url_col is None:
        return []  # cannot parse this file

    rows = []

    for _, r in df.iterrows():
        try:
            url = str(r[url_col]).strip()
            if not url or url.lower() in ("nan", "none"):
                continue

            # Default: unknown
            label = None

            if label_col is not None:
                raw = r[label_col]

                # Normalize to 0/1
                if isinstance(raw, str):
                    val = raw.strip().lower()
                    if val in ("phishing", "malicious", "bad", "1", "true", "yes"):
                        label = 1
                    elif val in ("benign", "legitimate", "good", "0", "false", "no"):
                        label = 0
                    else:
                        try:
                            label = int(float(val))
                            label = 1 if label != 0 else 0
                        except:
                            label = None
                else:
                    try:
                        label = int(raw)
                        label = 1 if label != 0 else 0
                    except:
                        label = None

            if label is None:
                continue

            rows.append((url, int(label)))
        except:
            continue

    return rows


def main():
    print("📌 Searching Kaggle CSV files in:", KAGGLE_DIR)
    csvs = find_csv_files()

    if not csvs:
        print("❌ No CSV files found in Kaggle folder.")
        return

    all_rows = []

    for f in csvs:
        print(f"→ Parsing: {os.path.basename(f)}")
        try:
            df = pd.read_csv(f, low_memory=False)
        except Exception as e:
            print(f"   ❌ Failed to read {f}: {e}")
            continue

        extracted = extract_from_df(df)
        print(f"   ✓ Extracted {len(extracted)} rows")

        all_rows.extend(extracted)

    if not all_rows:
        print("❌ No usable rows extracted. Dataset structure may differ.")
        return

    # Deduplicate
    seen = set()
    final = []
    for url, label in all_rows:
        if url not in seen:
            seen.add(url)
            final.append((url, label))

    # Save output
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["url", "label"])
        for url, label in final:
            writer.writerow([url, label])

    print(f"\n✅ DONE! Wrote {len(final)} rows to:")
    print("   ", OUT_CSV)


if __name__ == "__main__":
    main()
