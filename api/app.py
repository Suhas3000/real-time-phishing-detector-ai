# api/app.py
import os
import json
import traceback
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from api.predict import load_model, predict_url  # predict_url if you have it
from api.feature_extractor import extract_features

import csv

app = FastAPI(title="Real-Time Phish AI (debug-enabled)")

# --- Request models --------------------------------------------------------
class PredictRequest(BaseModel):
    url: str

class PredictResponse(BaseModel):
    label: str
    confidence: float

class LabelRequest(BaseModel):
    url: str
    label: int  # 0 = benign, 1 = phishing
    source: str = "extension"

# --- Simple health and predict routes -------------------------------------
@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    """
    Simple predict endpoint that uses api.predict.predict_url if available.
    """
    try:
        res = predict_url(req.url)
        # Ensure safe types
        label = str(res.get("label", "0"))
        confidence = res.get("confidence", 0.0)
        try:
            confidence = float(confidence)
            if not (confidence == confidence):  # NaN check
                confidence = 0.0
        except Exception:
            confidence = 0.0
        return {"label": label, "confidence": confidence}
    except Exception as e:
        # fallback safe return
        print("Predict error:", e)
        traceback.print_exc()
        return {"label": "0", "confidence": 0.0}

# --- Inspect route (robust) ------------------------------------------------
@app.post("/inspect")
async def inspect(req: PredictRequest):
    """
    Returns extracted features, a stable feature vector (if feature order file exists),
    model probabilities and classes when available.
    """
    try:
        url = req.url
        feats = extract_features(url)

        # Try to get the canonical feature order from disk (training may have saved this)
        feature_order_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml", "features_tfidf.json")
        if feature_order_file and os.path.exists(feature_order_file):
            try:
                with open(feature_order_file, "r", encoding="utf-8") as fh:
                    keys = json.load(fh)
            except Exception:
                keys = list(feats.keys())
        else:
            keys = list(feats.keys())

        # build ordered feature vector (fill missing with 0)
        feature_vector = [feats.get(k, 0) for k in keys]

        # load model and try to get probabilities
        model = load_model()
        result = {"features": feats, "feature_vector": feature_vector}

        if model is None:
            result["note"] = "no model loaded"
            return result

        proba = None
        # Try several ways to call predict_proba
        try:
            # try calling model.predict_proba(url)
            try:
                p = model.predict_proba(url)
                # normalize shape
                if isinstance(p, (list, tuple, np.ndarray)) and not isinstance(p[0], (list, tuple, np.ndarray)):
                    proba = np.array(p)
                else:
                    proba = np.array(p)[0]
            except Exception:
                # try list input
                p = model.predict_proba([url])
                if isinstance(p, (list, tuple, np.ndarray)) and not isinstance(p[0], (list, tuple, np.ndarray)):
                    proba = np.array(p)
                else:
                    proba = np.array(p)[0]
        except Exception:
            # fallback: numeric vector input
            try:
                X = np.array([feature_vector])
                p = model.predict_proba(X)
                proba = np.array(p)[0]
            except Exception:
                proba = None

        if proba is not None:
            # get classes robustly
            try:
                if hasattr(model, "clf") and hasattr(model.clf, "classes_"):
                    classes = list(model.clf.classes_)
                elif hasattr(model, "classes_"):
                    classes = list(model.classes_)
                else:
                    classes = list(range(len(proba)))
            except Exception:
                classes = list(range(len(proba)))

            # coerce to strings
            safe_classes = [str(c) for c in classes]
            idx = int(np.argmax(proba)) if len(proba) > 0 else 0

            result["proba"] = proba.tolist()
            result["classes"] = safe_classes
            result["predicted_index"] = int(idx)
            result["predicted_label"] = safe_classes[idx] if idx < len(safe_classes) else str(idx)
        else:
            result["proba"] = None
            result["classes"] = None

        return result

    except Exception as e:
        print("Inspect error:", e)
        traceback.print_exc()
        return {"error": str(e)}

# --- Label endpoint: safe append for user feedback -------------------------
@app.post("/label")
async def add_label(req: LabelRequest):
    """
    Append a user-labeled URL to ml/data/raw/urls_labeled.csv.
    Does NOT retrain automatically.
    """
    try:
        root = os.path.dirname(os.path.dirname(__file__))
        out = os.path.join(root, "ml", "data", "raw", "urls_labeled.csv")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        # Append row
        with open(out, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([req.url, int(req.label)])
        return {"ok": True, "msg": "Appended"}
    except Exception as e:
        print("Label append error:", e)
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# --- (Optional) other helpful endpoints can go here ------------------------
