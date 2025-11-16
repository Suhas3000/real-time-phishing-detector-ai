# api/url_classifier.py
import numpy as np
from scipy import sparse
from api.feature_extractor import extract_features

class URLClassifier:
    """
    Wrapper that holds:
      - `vectorizer` : a fitted sklearn TfidfVectorizer (on raw URLs)
      - `clf` : a fitted classifier with predict_proba / predict
      - `feature_keys` : ordered list of numeric features from extract_features
    Provides:
      - predict(url) and predict_proba(url)
    """
    def __init__(self, vectorizer, clf, feature_keys):
        self.vectorizer = vectorizer
        self.clf = clf
        self.feature_keys = list(feature_keys)

    def _build_numeric(self, urls):
        rows = []
        for u in urls:
            feats = extract_features(u)
            row = [feats.get(k, 0) for k in self.feature_keys]
            rows.append(row)
        return np.array(rows, dtype=float)

    def _transform(self, urls):
        # vectorizer -> sparse matrix, numeric -> dense (or sparse)
        tfidf = self.vectorizer.transform(urls)
        numeric = self._build_numeric(urls)
        # convert numeric to sparse and hstack
        numeric_sp = sparse.csr_matrix(numeric)
        X = sparse.hstack([tfidf, numeric_sp], format='csr')
        return X

    def predict(self, urls):
        # urls can be single string or list
        single = False
        if isinstance(urls, str):
            urls = [urls]
            single = True
        X = self._transform(urls)
        preds = self.clf.predict(X)
        return preds[0] if single else preds

    def predict_proba(self, urls):
        single = False
        if isinstance(urls, str):
            urls = [urls]
            single = True
        X = self._transform(urls)
        proba = self.clf.predict_proba(X)
        return proba[0] if single else proba
