# api/app_fixed.py - WITH CORS FIX
import os
import sys
import json
import traceback
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import joblib

# Fix import paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from api.feature_extractor import extract_features
from api.url_classifier import URLClassifier

app = FastAPI(title="Real-Time Phish AI API")

# === CRITICAL CORS FIX FOR CHROME EXTENSIONS ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Request models
class PredictRequest(BaseModel):
    url: str

class PredictResponse(BaseModel):
    label: str
    confidence: float

class LabelRequest(BaseModel):
    url: str
    label: int
    source: str = "extension"

# Load model
MODEL_PATH = os.path.join(PROJECT_ROOT, "api", "model.pkl")
print(f"🔧 Loading model from: {MODEL_PATH}")

try:
    model = joblib.load(MODEL_PATH)
    print("✅ Model loaded successfully!")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    model = None

# Simple predict function
def simple_predict(url):
    if model is None:
        return {"label": "0", "confidence": 0.0}
    
    try:
        prediction = model.predict([url])[0]
        probabilities = model.predict_proba([url])[0]
        confidence = float(probabilities[prediction])
        
        return {
            "label": "1" if prediction == 1 else "0",
            "confidence": confidence
        }
    except Exception as e:
        print(f"Prediction error: {e}")
        return {"label": "0", "confidence": 0.0}

# API Routes
@app.get("/health")
async def health():
    return JSONResponse({
        "status": "ready" if model else "error",
        "model_loaded": model is not None
    })

@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    try:
        result = simple_predict(req.url)
        return JSONResponse(result)
    except Exception as e:
        print("Predict error:", e)
        return JSONResponse({"label": "0", "confidence": 0.0})

@app.post("/inspect")
async def inspect(req: PredictRequest):
    try:
        url = req.url
        features = extract_features(url)
        
        feature_order_file = os.path.join(PROJECT_ROOT, "ml", "features_tfidf.json")
        if os.path.exists(feature_order_file):
            with open(feature_order_file, "r", encoding="utf-8") as f:
                feature_keys = json.load(f)
        else:
            feature_keys = list(features.keys())
        
        feature_vector = [features.get(k, 0) for k in feature_keys]
        
        result = {
            "url": url,
            "features": features,
            "feature_vector": feature_vector,
            "feature_keys": feature_keys
        }
        
        if model is not None:
            try:
                prediction = model.predict([url])[0]
                probabilities = model.predict_proba([url])[0]
                confidence = float(probabilities[prediction])
                
                result.update({
                    "predicted_label": "phish" if prediction == 1 else "safe",
                    "predicted_index": int(prediction),
                    "proba": [float(p) for p in probabilities],
                    "confidence": confidence,
                    "classes": ["safe", "phish"]
                })
            except Exception as e:
                result["prediction_error"] = str(e)
        else:
            result["model_error"] = "Model not loaded"
        
        return JSONResponse(result)
        
    except Exception as e:
        print("Inspect error:", e)
        return JSONResponse({"error": str(e)})

@app.post("/label")
async def add_label(req: LabelRequest):
    try:
        import csv
        root = PROJECT_ROOT
        out_file = os.path.join(root, "ml", "data", "raw", "urls_labeled.csv")
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        
        with open(out_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([req.url, int(req.label)])
            
        return JSONResponse({"ok": True, "message": "Label saved successfully"})
        
    except Exception as e:
        print("Label error:", e)
        return JSONResponse({"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Real-Time Phish AI API...")
    print("📊 Endpoints:")
    print("   POST /predict  - Get URL prediction")
    print("   POST /inspect  - Get detailed analysis")
    print("   POST /label    - Save training data")
    print("   GET  /health   - API status")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)