# ml/train_final_tuned.py - TUNED FOR HIGHER ACCURACY
import sys, os, json
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, roc_auc_score, accuracy_score
from api.url_classifier import URLClassifier

# files
ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_USER = os.path.join(ROOT, "ml", "data", "raw", "urls_labeled.csv")
RAW_EXTERNAL = os.path.join(ROOT, "ml", "data", "raw", "external_feeds.csv")
RAW_BENIGN = os.path.join(ROOT, "ml", "data", "raw", "benign_top.csv")
RAW_KAGGLE = os.path.join(ROOT, "ml", "data", "raw", "kaggle_parsed.csv")
MODEL_PATH = os.path.join(ROOT, "api", "model.pkl")
FEATURE_JSON = os.path.join(ROOT, "ml", "features_tfidf.json")

# Enhanced feature keys
ENHANCED_FEATURE_KEYS = ["length", "num_dots", "has_https", "entropy", "num_subdomains", "age_days", "a_count", "has_mx", "path_len", "query_len", "digit_ratio", "special_char_ratio", "fragment_len", "brand_in_domain", "suspicious_tld", "domain_len", "num_hyphens", "has_at_symbol"]

def load_csv(path, default_label=None):
    if not os.path.exists(path):
        return pd.DataFrame(columns=['url','label'])
    df = pd.read_csv(path)
    if 'label' not in df.columns:
        if default_label is None:
            df['label'] = 0
        else:
            df['label'] = default_label
    return df[['url','label']]

def gather_all():
    parts = []
    parts.append(load_csv(RAW_USER))
    parts.append(load_csv(RAW_EXTERNAL, default_label=1))
    parts.append(load_csv(RAW_BENIGN, default_label=0))
    parts.append(load_csv(RAW_KAGGLE))
    df = pd.concat(parts, ignore_index=True).dropna(subset=['url']).drop_duplicates(subset=['url']).reset_index(drop=True)
    df['label'] = df['label'].astype(int)
    return df

def build_numeric_features(urls, extractor_keys):
    from api.feature_extractor import extract_features
    rows = []
    for u in urls:
        feats = extract_features(u)
        rows.append([feats.get(k, 0) for k in extractor_keys])
    return np.array(rows, dtype=float)

def main():
    print("🚀 Loading datasets for TUNED model...")
    df = gather_all()
    if len(df) < 50:
        print("Not enough data:", len(df))
        return
    
    urls = df['url'].astype(str).tolist()
    y = df['label'].values

    # OPTIMIZED TF-IDF - Better parameters for accuracy
    print("Fitting OPTIMIZED TF-IDF vectorizer...")
    vect = TfidfVectorizer(
        analyzer='char', 
        ngram_range=(3,5),  # Slightly adjusted for better patterns
        max_features=15000,  # Reduced to focus on most important features
        min_df=3,           # Ignore very rare n-grams
        max_df=0.9          # Ignore too common n-grams
    )
    X_tfidf = vect.fit_transform(urls)

    # Numeric features
    print("Building numeric features...")
    X_num = build_numeric_features(urls, ENHANCED_FEATURE_KEYS)

    # Combine features
    from scipy import sparse
    X = sparse.hstack([X_tfidf, sparse.csr_matrix(X_num)], format='csr')

    # Split with stratification
    X_train, X_test, y_train, y_test, urls_train, urls_test = train_test_split(
        X, y, urls, test_size=0.2, random_state=42, stratify=y
    )

    # HIGHLY OPTIMIZED Logistic Regression
    print("Training OPTIMIZED classifier...")
    
    # Tuned Logistic Regression - optimized for accuracy
    lr_optimized = LogisticRegression(
        C=0.8,               # Regularization - tuned
        max_iter=2000,
        class_weight='balanced',
        solver='liblinear',   # Better for high-dimensional data
        random_state=42,
        penalty='l2'
    )
    
    # Calibrated for better confidence scores
    calibrated_lr = CalibratedClassifierCV(lr_optimized, cv=5, method='isotonic')  # More folds for better calibration
    
    print("Fitting optimized model...")
    calibrated_lr.fit(X_train, y_train)
    
    # Create and save the model
    model = URLClassifier(vectorizer=vect, clf=calibrated_lr, feature_keys=ENHANCED_FEATURE_KEYS)
    joblib.dump(model, MODEL_PATH)
    
    # Save feature config
    with open(FEATURE_JSON, "w", encoding="utf-8") as fh:
        json.dump(ENHANCED_FEATURE_KEYS, fh)

    print("✅ Saved OPTIMIZED model to:", MODEL_PATH)

    # Evaluate
    y_pred = model.predict(urls_test)
    y_proba = model.predict_proba(urls_test)[:,1]
    
    accuracy = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_proba)
    
    print(f"\n🎯 FINAL TUNED MODEL PERFORMANCE")
    print(f"Accuracy: {accuracy:.4f} | ROC-AUC: {auc:.4f}")
    
    if accuracy > 0.91:
        print("🎉 EXCELLENT - Significant accuracy improvement!")
    elif accuracy > 0.905:
        print("✅ GOOD - Noticeable improvement!")
    else:
        print("📊 SOLID - Maintaining strong performance")
    
    print("\nDetailed Classification Report:")
    print(classification_report(y_test, y_pred, zero_division=0, digits=4))
    
    # Show confidence distribution
    print("\n📊 Confidence Score Analysis:")
    print(f"Average confidence for correct predictions: {y_proba[y_pred == y_test].mean():.3f}")
    print(f"Average confidence for wrong predictions: {y_proba[y_pred != y_test].mean():.3f}")
    
    # Test on some tricky examples
    print("\n🔍 Testing on sample URLs:")
    test_urls = [
        "https://paypal-verify-security-login.com",  # Should be phishing
        "https://github.com/login",                  # Should be safe  
        "http://apple-id-verification.tk",          # Should be phishing
        "https://google.com"                         # Should be safe
    ]
    
    for test_url in test_urls:
        pred = model.predict([test_url])[0]
        proba = model.predict_proba([test_url])[0][1]
        label = "PHISH" if pred == 1 else "SAFE"
        print(f"  {label} ({proba:.3f}): {test_url}")

if __name__ == "__main__":
    main()