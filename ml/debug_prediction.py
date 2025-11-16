# ml/debug_prediction.py - DEBUG WHY SKILLS.GOOGLE IS FLAGGED
import sys
import os
import joblib
import json

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, PROJECT_ROOT)

from api.feature_extractor import extract_features

MODEL_PATH = os.path.join(PROJECT_ROOT, "api", "model.pkl")
FEATURE_JSON = os.path.join(PROJECT_ROOT, "ml", "features_tfidf.json")

def debug_url(url):
    print(f"🔍 DEBUGGING: {url}")
    print("=" * 60)
    
    # Load model
    try:
        model = joblib.load(MODEL_PATH)
        print("✅ Model loaded successfully")
    except Exception as e:
        print(f"❌ Model load failed: {e}")
        return
    
    # Extract features
    features = extract_features(url)
    print("\n📊 EXTRACTED FEATURES:")
    for key, value in features.items():
        print(f"   {key}: {value}")
    
    # Check critical features
    print("\n🚨 CRITICAL FEATURES ANALYSIS:")
    critical_features = [
        'brand_in_domain', 'legitimate_brand_subdomain', 'is_google_domain',
        'has_legitimate_subdomain', 'suspicious_tld', 'is_cybersecurity_domain'
    ]
    
    for feature in critical_features:
        value = features.get(feature, 'MISSING')
        status = "❌" if (feature in ['brand_in_domain', 'suspicious_tld'] and value == 1) else "✅"
        print(f"   {status} {feature}: {value}")
    
    # Get prediction
    try:
        prediction = model.predict([url])[0]
        probabilities = model.predict_proba([url])[0]
        confidence = probabilities[prediction]
        
        print(f"\n🎯 PREDICTION:")
        print(f"   Result: {'PHISHING' if prediction == 1 else 'SAFE'}")
        print(f"   Confidence: {confidence:.3f}")
        print(f"   Probabilities: Safe={probabilities[0]:.3f}, Phish={probabilities[1]:.3f}")
        
    except Exception as e:
        print(f"❌ Prediction failed: {e}")

if __name__ == "__main__":
    test_urls = [
        "https://skills.google.com",
        "https://www.skills.google.com",
        "https://paypal-security-login.com",  # Should be phishing
        "https://github.com"  # Should be safe
    ]
    
    for url in test_urls:
        debug_url(url)
        print("\n" + "="*60 + "\n")