# ml/train_enhanced.py - ENHANCED VERSION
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
from sklearn.metrics import classification_report, roc_auc_score
from api.url_classifier import URLClassifier

# files
ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_USER = os.path.join(ROOT, "ml", "data", "raw", "urls_labeled.csv")
RAW_EXTERNAL = os.path.join(ROOT, "ml", "data", "raw", "external_feeds.csv")
RAW_BENIGN = os.path.join(ROOT, "ml", "data", "raw", "benign_top.csv")
RAW_KAGGLE = os.path.join(ROOT, "ml", "data", "raw", "kaggle_parsed.csv")
MODEL_PATH = os.path.join(ROOT, "api", "model.pkl")
FEATURE_JSON = os.path.join(ROOT, "ml", "features_tfidf.json")

# ENHANCED feature keys - matches our new feature_extractor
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
    # ensure label int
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
    print("Loading datasets...")
    df = gather_all()
    if len(df) < 50:
        print("Not enough data:", len(df))
        return
    urls = df['url'].astype(str).tolist()
    y = df['label'].values

    # ENHANCED TF-IDF - Better character n-grams
    print("Fitting ENHANCED TF-IDF vectorizer...")
    vect = TfidfVectorizer(analyzer='char', ngram_range=(2,5), max_features=25000, min_df=2)
    X_tfidf = vect.fit_transform(urls)

    # ENHANCED numeric features
    print("Building ENHANCED numeric features...")
    X_num = build_numeric_features(urls, ENHANCED_FEATURE_KEYS)

    # Combine features
    from scipy import sparse
    X = sparse.hstack([X_tfidf, sparse.csr_matrix(X_num)], format='csr')

    # Split
    X_train, X_test, y_train, y_test, urls_train, urls_test = train_test_split(
        X, y, urls, test_size=0.2, random_state=42, 
        stratify=y if len(set(y))>1 else None
    )

    # ENHANCED MODEL - Simple Ensemble Approach
    print("Training ENHANCED classifier (Ensemble + calibration)...")
    
    # Option 1: Logistic Regression (your current, but optimized)
    lr_base = LogisticRegression(max_iter=2000, class_weight='balanced', solver='liblinear', C=0.5)
    lr_model = CalibratedClassifierCV(lr_base, cv=3)
    lr_model.fit(X_train, y_train)
    
    # Option 2: Random Forest (for ensemble)
    rf_model = RandomForestClassifier(
        n_estimators=100, 
        max_depth=15, 
        min_samples_split=5,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train, y_train)

    # Create ensemble wrapper
    class EnsembleClassifier:
        def __init__(self, lr_model, rf_model, vectorizer, feature_keys):
            self.lr_model = lr_model
            self.rf_model = rf_model
            self.vectorizer = vectorizer
            self.feature_keys = feature_keys
            
        def predict_proba(self, urls):
            from api.feature_extractor import extract_features
            from scipy import sparse
            
            # Transform URLs
            X_tfidf = self.vectorizer.transform(urls)
            X_num = np.array([[extract_features(u).get(k, 0) for k in self.feature_keys] for u in urls])
            X = sparse.hstack([X_tfidf, sparse.csr_matrix(X_num)], format='csr')
            
            # Average probabilities from both models
            lr_proba = self.lr_model.predict_proba(X)[:, 1]
            rf_proba = self.rf_model.predict_proba(X)[:, 1]
            ensemble_proba = (lr_proba * 0.7 + rf_proba * 0.3)  # Weighted average
            
            return np.column_stack([1 - ensemble_proba, ensemble_proba])
        
        def predict(self, urls, threshold=0.5):
            proba = self.predict_proba(urls)[:, 1]
            return (proba >= threshold).astype(int)

    # Create and save ensemble model
    ensemble_model = EnsembleClassifier(lr_model, rf_model, vect, ENHANCED_FEATURE_KEYS)
    
    # For compatibility with your existing API, we'll save the LR model as primary
    # but you can switch to ensemble later
    model = URLClassifier(vectorizer=vect, clf=lr_model, feature_keys=ENHANCED_FEATURE_KEYS)
    joblib.dump(model, MODEL_PATH)
    
    # Save enhanced feature config
    with open(FEATURE_JSON, "w", encoding="utf-8") as fh:
        json.dump(ENHANCED_FEATURE_KEYS, fh)

    print("Saved ENHANCED model to:", MODEL_PATH)

    # Evaluate
    y_pred = model.predict(urls_test)
    y_proba = model.predict_proba(urls_test)[:,1]
    
    print("\n=== ENHANCED MODEL PERFORMANCE ===")
    print("Classification report (test set):")
    print(classification_report(y_test, y_pred, zero_division=0))
    
    try:
        auc = roc_auc_score(y_test, y_proba)
        print(f"ROC AUC: {auc:.4f}")
        if auc > 0.97:
            print("🎉 EXCELLENT - Model significantly improved!")
        elif auc > 0.95:
            print("✅ GOOD - Model shows improvement!")
    except Exception as e:
        print("AUC calculation failed:", e)

    # Test ensemble too
    print("\n=== ENSEMBLE MODEL PERFORMANCE ===")
    y_pred_ensemble = ensemble_model.predict(urls_test)
    y_proba_ensemble = ensemble_model.predict_proba(urls_test)[:,1]
    print(classification_report(y_test, y_pred_ensemble, zero_division=0))
    
    try:
        ensemble_auc = roc_auc_score(y_test, y_proba_ensemble)
        print(f"Ensemble ROC AUC: {ensemble_auc:.4f}")
    except Exception as e:
        print("Ensemble AUC calculation failed:", e)

if __name__ == "__main__":
    main()