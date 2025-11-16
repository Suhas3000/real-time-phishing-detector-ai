# ml/train_tfidf.py
import sys, os, json
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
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

# feature keys — must match api.feature_extractor extract_features keys
FEATURE_KEYS = ['length','num_dots','has_https','entropy','num_subdomains','age_days','a_count','has_mx','path_len','query_len']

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
    # use api.feature_extractor.extract_features lazily inside URLClassifier, but we need numeric matrix for training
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

    # TF-IDF (char n-grams)
    print("Fitting TF-IDF vectorizer...")
    vect = TfidfVectorizer(analyzer='char', ngram_range=(3,6), max_features=20000)
    X_tfidf = vect.fit_transform(urls)

    # numeric features
    print("Building numeric features (may perform DNS/WHOIS lookups if not cached)...")
    X_num = build_numeric_features(urls, FEATURE_KEYS)

    # combine
    from scipy import sparse
    X = sparse.hstack([X_tfidf, sparse.csr_matrix(X_num)], format='csr')

    # split
    X_train, X_test, y_train, y_test, urls_train, urls_test = train_test_split(X, y, urls, test_size=0.2, random_state=42, stratify=y if len(set(y))>1 else None)

    # classifier
    print("Training classifier (LogisticRegression + calibration)...")
    # replace with this
    base = LogisticRegression(max_iter=5000, class_weight='balanced', solver='lbfgs')

    clf = CalibratedClassifierCV(base, cv=3)
    clf.fit(X_train, y_train)

    # Save wrapper
    model = URLClassifier(vectorizer=vect, clf=clf, feature_keys=FEATURE_KEYS)
    joblib.dump(model, MODEL_PATH)
    with open(FEATURE_JSON, "w", encoding="utf-8") as fh:
        json.dump(FEATURE_KEYS, fh)

    print("Saved model to:", MODEL_PATH)

    # Evaluate
    y_pred = model.predict(urls_test)
    y_proba = model.predict_proba(urls_test)[:,1]
    print("\nClassification report (test set):")
    print(classification_report(y_test, y_pred, zero_division=0))
    try:
        print("ROC AUC:", roc_auc_score(y_test, y_proba))
    except Exception:
        pass

if __name__ == "__main__":
    main()
