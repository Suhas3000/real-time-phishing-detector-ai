# ml/fix_false_positives.py - EMERGENCY FALSE POSITIVE FIX
import pandas as pd
import os

ROOT = os.path.dirname(os.path.dirname(__file__))
TRAINING_DATA = os.path.join(ROOT, "ml", "data", "raw", "urls_labeled.csv")

# Legitimate sites that are being falsely flagged
false_positive_sites = [
    # Google domains
    "https://skills.google.com",
    "https://www.skills.google.com", 
    "https://developers.google.com",
    "https://cloud.google.com",
    "https://console.cloud.google.com",
    "https://myaccount.google.com",
    "https://docs.google.com",
    "https://drive.google.com",
    "https://sites.google.com",
    
    # Other legitimate subdomains
    "https://academy.hackthebox.com",
    "https://learn.microsoft.com",
    "https://education.github.com",
    "https://training.apple.com",
    "https://developer.apple.com",
    
    # Common false positives
    "https://support.apple.com",
    "https://help.github.com",
    "https://blog.google.com",
    "https://news.microsoft.com"
]

def emergency_fix_false_positives():
    print("🚨 APPLYING EMERGENCY FALSE POSITIVE FIX...")
    
    # Load existing data
    if os.path.exists(TRAINING_DATA):
        df = pd.read_csv(TRAINING_DATA)
        print(f"📊 Current training data: {len(df)} URLs")
    else:
        df = pd.DataFrame(columns=['url', 'label'])
        print("📊 Creating new training data file")
    
    # Add false positive sites as SAFE examples
    added_count = 0
    for site in false_positive_sites:
        if site not in df['url'].values:
            df = pd.concat([df, pd.DataFrame([{'url': site, 'label': 0}])], ignore_index=True)
            added_count += 1
            print(f"✅ Added: {site}")
    
    if added_count > 0:
        df.to_csv(TRAINING_DATA, index=False)
        print(f"🎯 Added {added_count} legitimate sites to training data")
    else:
        print("ℹ️  All sites already in training data")
    
    # Show statistics
    safe_count = len(df[df['label'] == 0])
    phish_count = len(df[df['label'] == 1])
    print(f"📊 Final counts - Safe: {safe_count}, Phishing: {phish_count}")
    
    return df

if __name__ == "__main__":
    emergency_fix_false_positives()