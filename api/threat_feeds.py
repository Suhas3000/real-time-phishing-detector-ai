"""
Robust threat feed downloader + local fallback (improved parsing).

- Handles commented CSVs (lines starting with '#')
- Finds URL-like cells by simple heuristic (starts with http:// or https://)
- Writes ml/data/raw/external_feeds.csv with columns: url,label
Run:
    python api\\threat_feeds.py
"""
import os
import csv
import requests
import re
from time import sleep

ROOT = os.path.dirname(os.path.dirname(__file__))
OUT_CSV = os.path.join(ROOT, "ml", "data", "raw", "external_feeds.csv")
LOCAL_MANUAL = os.path.join(ROOT, "ml", "data", "raw", "manual_feeds.txt")

REMOTE_FEEDS = [
    "https://urlhaus.abuse.ch/downloads/csv/",
    "https://urlhaus.abuse.ch/downloads/csv_download/",
    "https://data.phishtank.com/data/online-valid.csv",
]

URL_RE = re.compile(r"https?://[^\s\"'<>]+")

def fetch_text(url):
    print("Attempting:", url)
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        text = resp.text.splitlines()
        print(f"Downloaded {len(text)} raw lines from {url}")
        return text
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return []

def parse_lines_for_urls(lines):
    urls = []
    if not lines:
        return urls
    # skip comment/header lines that start with '#'
    cleaned = [ln for ln in lines if not ln.strip().startswith("#")]
    # try CSV parse first
    try:
        reader = csv.reader(cleaned)
        rows = list(reader)
    except Exception:
        rows = [ln.split(",") for ln in cleaned]

    # if first row appears header-like, try detect url column
    url_idx = None
    if rows:
        header = rows[0]
        # header cell names may include 'url','urlhaus_url','phish_url'
        for i, h in enumerate(header):
            if isinstance(h, str) and h.strip():
                hn = h.strip().lower()
                if "url" in hn or "link" in hn:
                    url_idx = i
                    break
    # collect urls
    if url_idx is not None:
        for r in rows[1:]:
            if len(r) > url_idx:
                cell = r[url_idx].strip()
                m = URL_RE.search(cell)
                if m:
                    urls.append(m.group(0))
    else:
        # fallback: scan every cell for an url-like substring
        for r in rows:
            for cell in r:
                if cell:
                    cell = str(cell)
                    m = URL_RE.search(cell)
                    if m:
                        urls.append(m.group(0))
                        break
    # final cleaning & dedupe preserving order
    seen = set()
    out = []
    for u in urls:
        u = u.strip()
        if not u:
            continue
        if u in seen:
            continue
        seen.add(u)
        out.append(u)
    return out

def read_local_manual():
    urls = []
    if os.path.exists(LOCAL_MANUAL):
        print("Reading local manual feeds from", LOCAL_MANUAL)
        with open(LOCAL_MANUAL, "r", encoding="utf-8") as fh:
            for line in fh:
                u = line.strip()
                if not u:
                    continue
                if u.startswith("http://http://"):
                    u = u.replace("http://http://", "http://")
                urls.append(u)
        print("Loaded", len(urls), "local manual URLs")
    else:
        print("No local manual_feeds.txt found (optional).")
    return urls

def write_out_csv(urls, out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["url", "label"])
        for u in urls:
            writer.writerow([u, "1"])
    print("Wrote", len(urls), "urls to", out_path)

def main():
    all_urls = []

    for feed in REMOTE_FEEDS:
        lines = fetch_text(feed)
        if not lines:
            continue
        parsed = parse_lines_for_urls(lines)
        print(f"Parsed {len(parsed)} urls from {feed}")
        all_urls.extend(parsed)
        sleep(0.2)

    # local fallback
    local = read_local_manual()
    all_urls.extend(local)

    # normalize: ensure scheme, basic filtering
    normalized = []
    for u in all_urls:
        if not u:
            continue
        if not (u.startswith("http://") or u.startswith("https://")):
            if "." in u:
                u = "http://" + u
            else:
                continue
        normalized.append(u.strip())

    normalized = list(dict.fromkeys(normalized))
    if not normalized:
        print("No feeds obtained. Add manual URLs to:", LOCAL_MANUAL)
        return
    write_out_csv(normalized, OUT_CSV)

if __name__ == "__main__":
    main()
