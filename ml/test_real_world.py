# ml/test_real_world.py - TEST ON UNSEEN DATA
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import pandas as pd
from api.url_classifier import URLClassifier

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "api", "model.pkl")

def test_real_urls():
    """Test the model on real-world URLs it hasn't seen before"""
    
    # Load your trained model
    model = joblib.load(MODEL_PATH)
    
    # Real-world test cases - mix of obvious and tricky examples
    test_urls = [
        # Obvious phishing
        "https://paypal-security-verification-login.com",
        "http://apple-id-verify-account.tk",
        "https://microsoft-online-security-update.ga",
        "https://netflix-payment-update.biz/login",
        
        # Subtle phishing  
        "https://paypa1-verification.com",  # Character substitution
        "https://faceb00k-login.security-check.com",
        "https://amaz0n-account-verify.net",
        
        # Legitimate sites (should be safe)
        "https://github.com",
        "https://stackoverflow.com/questions",
        "https://docs.python.org/3/",
        "https://www.google.com/search?q=python",
        
        # Gray area - potentially suspicious
        "https://secure-login-platform.com",
        "https://account-verification-service.net",
        "https://payment-gateway-update.com"
    ]
    
    print("🔍 REAL-WORLD URL TESTING")
    print("=" * 60)
    
    results = []
    for url in test_urls:
        prediction = model.predict([url])[0]
        probability = model.predict_proba([url])[0][1]
        confidence = probability if prediction == 1 else (1 - probability)
        
        status = "🚨 PHISH" if prediction == 1 else "✅ SAFE"
        results.append({
            'url': url,
            'prediction': status,
            'confidence': f"{confidence:.3f}",
            'phishing_prob': f"{probability:.3f}"
        })
        
        print(f"{status} ({confidence:.3f}) - {url}")
    
    return results

def analyze_confidence_scores():
    """Analyze how confident the model is in its predictions"""
    print("\n📊 CONFIDENCE ANALYSIS")
    print("=" * 60)
    
    model = joblib.load(MODEL_PATH)
    
    # Test confidence thresholds
    test_cases = [
        "https://paypal.com",  # Legitimate
        "https://paypal-secure-login.com",  # Phishing
        "https://github.com",  # Legitimate  
        "https://github-verification.com",  # Phishing
    ]
    
    for url in test_cases:
        proba = model.predict_proba([url])[0]
        safe_confidence = proba[0]
        phishing_confidence = proba[1]
        
        print(f"\nURL: {url}")
        print(f"  Safe confidence: {safe_confidence:.4f}")
        print(f"  Phishing confidence: {phishing_confidence:.4f}")
        
        if max(safe_confidence, phishing_confidence) > 0.95:
            print("  ✅ HIGH CONFIDENCE")
        elif max(safe_confidence, phishing_confidence) > 0.8:
            print("  ⚠️  MEDIUM CONFIDENCE") 
        else:
            print("  🔄 LOW CONFIDENCE - Needs human review")

if __name__ == "__main__":
    test_real_urls()
    analyze_confidence_scores()