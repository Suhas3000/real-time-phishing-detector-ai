"""
Fetch a top-sites benign list and write ml/data/raw/benign_top.csv
This is best-effort: it tries some public sources. If remote fetch fails,
you can fill ml/data/raw/benign_top.csv manually (one URL per line).
"""
import os, csv, requests, time

ROOT = os.path.dirname(os.path.dirname(__file__))
OUT = os.path.join(ROOT, "ml", "data", "raw", "benign_top.csv")

CANDIDATES = [
    # best-effort sources (may change). script tolerates failures.
    "https://raw.githubusercontent.com/varunpant/top-1m/master/top-1m.csv",
    "https://data.iana.org/TLD/tlds-alpha-by-domain.txt",  # fallback not ideal
    "https://tranco-list.eu/top-1m.csv"  # may be protected/require token
]

def try_fetch(url):
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        return r.text
    except Exception as e:
        print("Fetch failed:", url, e)
        return None

def write_out(domains):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["url","label"])
        for d in domains:
            # ensure http:// prefix
            if not d.startswith("http"):
                d = "https://" + d.strip()
            writer.writerow([d, "0"])
    print("Wrote", len(domains), "benign entries to", OUT)

def extract_from_csv_text(text, limit=5000):
    domains = []
    for i, line in enumerate(text.splitlines()):
        if not line.strip(): continue
        # many lists are "rank,domain"
        if "," in line:
            parts = line.split(",")
            domain = parts[-1].strip()
        else:
            domain = line.strip()
        if domain and "." in domain:
            domains.append(domain)
        if len(domains) >= limit:
            break
    return domains

def main():
    domains = []
    for url in CANDIDATES:
        text = try_fetch(url)
        if not text:
            continue
        doms = extract_from_csv_text(text, limit=5000)
        if doms:
            domains = doms
            break
        time.sleep(1)
    if not domains:
        print("Remote fetch failed. Create ml/data/raw/benign_top.csv manually with one domain per line.")
        return
    write_out(domains[:5000])

if __name__ == "__main__":
    main()
