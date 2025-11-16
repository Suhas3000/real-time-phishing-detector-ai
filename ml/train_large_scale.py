# ml/train_large_scale.py - FOR LARGER DATASETS
import sys, os, json
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score, accuracy_score
from imblearn.over_sampling import SMOTE
from api.url_classifier import URLClassifier

ROOT = os.path.dirname(os.path.dirname(__file__))
MASTER_DATA = os.path.join(ROOT, "ml", "data", "raw", "master_dataset.csv")
MODEL_PATH = os.path.join(ROOT, "api", "model.pkl")
FEATURE_JSON = os.path.join(ROOT, "ml", "features_tfidf.json")

ENHANCED_FEATURE_KEYS = ["length", "num_dots", "has_https", "entropy", "num_subdomains", "age_days", "a_count", "has_mx", "path_len", "query_len", "digit_ratio", "special_char_ratio", "fragment_len", "brand_in_domain", "suspicious_tld", "domain_len", "num_hyphens", "has_at_symbol"]

def load_master_data():
    if not os.path.exists(MASTER_DATA):
        print("❌ Run data_collector.py first!")
        return None
    
    df = pd.read_csv(MASTER_DATA)
    print(f"📊 Loaded master dataset: {len(df)} URLs")
    print(f"   - Safe: {len(df[df['label']==0])}")
    print(f"   - Phishing: {len(df[df['label']==1])}")
    return df

def build_numeric_features(urls, extractor_keys):
    from api.feature_extractor import extract_features
    rows = []
    for u in urls:
        feats = extract_features(u)
        rows.append([feats.get(k, 0) for k in extractor_keys])
    return np.array(rows, dtype=float)

def main():
    print("🚀 LARGE SCALE TRAINING")
    df = load_master_data()
    if df is None:
        return
    
    # Balance dataset if needed
    safe_count = len(df[df['label']==0])
    phishing_count = len(df[df['label']==1])
    
    if abs(safe_count - phishing_count) > 0.3 * len(df):  # If imbalance > 30%
        print("⚖️ Balancing dataset...")
        min_class = min(safe_count, phishing_count)
        df_safe = df[df['label']==0].sample(min_class, random_state=42)
        df_phish = df[df['label']==1].sample(min_class, random_state=42)
        df = pd.concat([df_safe, df_phish])
        print(f"✅ Balanced to {len(df)} URLs")
    
    urls = df['url'].astype(str).tolist()
    y = df['label'].values
    
    # SCALED TF-IDF for larger datasets
    print("🔧 Fitting scaled TF-IDF...")
    vect = TfidfVectorizer(
        analyzer='char', 
        ngram_range=(2,5),
        max_features=20000,
        min_df=2,
        max_df=0.8,
        lowercase=True
    )
    X_tfidf = vect.fit_transform(urls)
    
    # Numeric features
    print("🔧 Building numeric features...")
    X_num = build_numeric_features(urls, ENHANCED_FEATURE_KEYS)
    
    # Combine
    from scipy import sparse
    X = sparse.hstack([X_tfidf, sparse.csr_matrix(X_num)], format='csr')
    
    # Train/test split
    X_train, X_test, y_train, y_test, urls_train, urls_test = train_test_split(
        X, y, urls, test_size=0.2, random_state=42, stratify=y
    )
    
    # Apply SMOTE for class balance in training
    print("⚖️ Applying SMOTE for class balance...")
    smote = SMOTE(random_state=42)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    
    # Optimized model for larger data
    print("🤖 Training on balanced data...")
    lr_optimized = LogisticRegression(
        C=0.7,
        max_iter=2000,
        class_weight='balanced',
        solver='liblinear',
        random_state=42
    )
    
    calibrated_lr = CalibratedClassifierCV(lr_optimized, cv=3, method='isotonic')
    calibrated_lr.fit(X_train_balanced, y_train_balanced)
    
    # Save model
    model = URLClassifier(vectorizer=vect, clf=calibrated_lr, feature_keys=ENHANCED_FEATURE_KEYS)
    joblib.dump(model, MODEL_PATH)
    
    with open(FEATURE_JSON, "w", encoding="utf-8") as fh:
        json.dump(ENHANCED_FEATURE_KEYS, fh)
    
    print("✅ Saved LARGE SCALE model")
    
    # Evaluate
    y_pred = model.predict(urls_test)
    y_proba = model.predict_proba(urls_test)[:,1]
    
    accuracy = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_proba)
    
    print(f"\n🎯 LARGE SCALE RESULTS")
    print(f"Accuracy: {accuracy:.4f} | ROC-AUC: {auc:.4f}")
    print(f"Dataset size: {len(df)} URLs")
    
    if accuracy > 0.92:
        print("🎉 EXCELLENT - Large dataset made a big difference!")
    elif accuracy > 0.91:
        print("✅ GOOD - Noticeable improvement with more data!")
    
    print("\nDetailed Report:")
    print(classification_report(y_test, y_pred, zero_division=0, digits=4))

if __name__ == "__main__":
    main()