# api/predict.py
import os
import joblib
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
_model = None

def load_model():
    global _model
    if _model is None:
        if os.path.exists(MODEL_PATH):
            _model = joblib.load(MODEL_PATH)
        else:
            _model = None
    return _model

def predict_url(url: str) -> dict:
    model = load_model()
    if model is None:
        return {"label": "0", "confidence": 0.0}
    # If model is our URLClassifier wrapper (has predict_proba accepting raw url), use directly
    try:
        # If model has predict_proba and accepts strings, we can call it
        proba = model.predict_proba(url)
        # If returned a single prob vector (len 2), pick class with max prob
        if isinstance(proba, (list, tuple, np.ndarray)):
            if isinstance(proba[0], (list, tuple, np.ndarray)):
                p = proba[0]
            else:
                p = proba
            idx = int(np.argmax(p))
            confidence = float(p[idx])
            # try to infer label mapping: if model.classes_ exists
            label = None
            if hasattr(model, "clf") and hasattr(model.clf, "classes_"):
                cls = model.clf.classes_
                label = str(cls[idx])
            elif hasattr(model, "classes_"):
                label = str(model.classes_[idx])
            else:
                label = str(idx)
            return {"label": label, "confidence": confidence}
    except Exception:
        pass

    # Fallback: old behavior — try using extract_features style numeric model
    try:
        from api.feature_extractor import extract_features
        feats = extract_features(url)
        keys = ['length', 'num_dots', 'has_https', 'entropy', 'age', 'a_count']
        x = [feats.get(k, 0) for k in keys]
        X = np.array([x])
        if hasattr(model, "predict_proba"):
            proba = model.predict_proba(X)[0]
            idx = int(np.argmax(proba))
            confidence = float(proba[idx])
            if hasattr(model, "classes_"):
                label = str(model.classes_[idx])
            else:
                label = str(idx)
            return {"label": label, "confidence": confidence}
    except Exception:
        pass

    # final fallback
    return {"label": "0", "confidence": 0.0}
