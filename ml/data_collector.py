# ml/data_collector.py - AUTOMATED DATA COLLECTION
import pandas as pd
import requests
import os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(ROOT, "ml", "data", "raw")

def download_phishing_data():
    """Download fresh phishing data from PhishTank"""
    print("📡 Downloading PhishTank data...")
    try:
        # PhishTank daily feed (free)
        url = "http://data.phishtank.com/data/online-valid.csv"
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            with open(os.path.join(DATA_DIR, "phishtank_live.csv"), "wb") as f:
                f.write(response.content)
            print("✅ Downloaded PhishTank data")
        else:
            print("❌ PhishTank download failed")
    except Exception as e:
        print(f"❌ PhishTank error: {e}")

def download_benign_data():
    """Download legitimate URLs"""
    print("📡 Downloading legitimate URLs...")
    try:
        # Tranco Top 10K legitimate sites
        url = "https://tranco-list.eu/top-1m.csv.zip"
        df = pd.read_csv(url, compression='zip', header=None, names=['rank','domain'])
        df['url'] = 'https://' + df['domain']
        df['label'] = 0
        df[['url', 'label']].head(20000).to_csv(os.path.join(DATA_DIR, "tranco_top_20k.csv"), index=False)
        print("✅ Downloaded Tranco top sites")
    except Exception as e:
        print(f"❌ Benign data error: {e}")

def combine_all_datasets():
    """Combine all available datasets"""
    datasets = []
    
    # Your existing data
    existing_files = [
        "urls_labeled.csv", "external_feeds.csv", "benign_top.csv", 
        "kaggle_parsed.csv", "phishtank_live.csv", "tranco_top_20k.csv"
    ]
    
    for file in existing_files:
        path = os.path.join(DATA_DIR, file)
        if os.path.exists(path):
            df = pd.read_csv(path)
            if 'url' in df.columns:
                if 'label' not in df.columns:
                    # Auto-label based on source
                    if 'phishtank' in file:
                        df['label'] = 1
                    else:
                        df['label'] = 0
                datasets.append(df[['url', 'label']])
                print(f"✅ Loaded {len(df)} URLs from {file}")
    
    if datasets:
        combined = pd.concat(datasets, ignore_index=True)
        combined = combined.drop_duplicates(subset=['url']).dropna(subset=['url'])
        print(f"🎯 Total combined dataset: {len(combined)} URLs")
        return combined
    else:
        print("❌ No datasets found")
        return None

if __name__ == "__main__":
    download_phishing_data()
    download_benign_data()
    combined_df = combine_all_datasets()
    if combined_df is not None:
        combined_df.to_csv(os.path.join(DATA_DIR, "master_dataset.csv"), index=False)
        print("💾 Saved master_dataset.csv")