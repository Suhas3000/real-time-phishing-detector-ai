import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from api.feature_extractor import extract_features

ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_USER_CSV = os.path.join(ROOT, "ml", "data", "raw", "urls_labeled.csv")
RAW_EXTERNAL = os.path.join(ROOT, "ml", "data", "raw", "external_feeds.csv")
MODEL_PATH = os.path.join(ROOT, "api", "model.pkl")

FEATURE_KEYS = ['length', 'num_dots', 'has_https', 'entropy', 'age', 'a_count']

def build_feature_vector(url):
    feats = extract_features(url)
    return [feats.get(k, 0) for k in FEATURE_KEYS]

def load_user_dataset():
    if not os.path.exists(RAW_USER_CSV):
        return pd.DataFrame(columns=["url","label"])
    return pd.read_csv(RAW_USER_CSV)

def load_external_feeds():
    if not os.path.exists(RAW_EXTERNAL):
        return pd.DataFrame(columns=["url","label"])
    return pd.read_csv(RAW_EXTERNAL)

def prepare_dataset():
    df_user = load_user_dataset()
    df_ext = load_external_feeds()
    # mark labels if missing
    if 'label' not in df_user.columns:
        df_user['label'] = 0
    if 'label' not in df_ext.columns:
        df_ext['label'] = 1
    # combine: user data + external (external are phishing=1)
    df = pd.concat([df_user, df_ext], ignore_index=True)
    df = df.dropna(subset=['url']).reset_index(drop=True)
    # simple dedupe
    df = df.drop_duplicates(subset=['url'])
    X = []
    y = []
    for _, row in df.iterrows():
        url = str(row['url']).strip()
        label = int(row.get('label', 0))
        X.append(build_feature_vector(url))
        y.append(label)
    return np.array(X), np.array(y), df

def main():
    X, y, df = prepare_dataset()
    if len(X) < 2:
        print("Not enough data to train. Add more rows to ml/data/raw/urls_labeled.csv or downloads.")
        return
    # if labels are heavily imbalanced, you may consider class_weight or resampling
    if len(set(y)) == 1:
        print("Warning: only one class present in dataset. Training may be trivial.")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y if len(set(y))>1 else None)
    clf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
    clf.fit(X_train, y_train)
    joblib.dump(clf, MODEL_PATH)
    print("Saved model to:", MODEL_PATH)
    y_pred = clf.predict(X_test)
    print("\nClassification report (test set):")
    print(classification_report(y_test, y_pred, zero_division=0))
    if len(set(y_test)) > 1:
        try:
            proba = clf.predict_proba(X_test)[:,1]
            print("ROC AUC:", roc_auc_score(y_test, proba))
        except Exception:
            pass

if __name__ == "__main__":
    main()
