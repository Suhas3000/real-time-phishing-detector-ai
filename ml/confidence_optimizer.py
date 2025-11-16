# ml/confidence_optimizer.py - OPTIMIZE CONFIDENCE THRESHOLDS
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, f1_score

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "api", "model.pkl")

def optimize_thresholds():
    """Find optimal confidence thresholds for the browser extension"""
    
    model = joblib.load(MODEL_PATH)
    
    # Test URLs with known labels
    test_cases = [
        # (url, true_label)
        ("https://paypal-security-verification-login.com", 1),
        ("https://github.com", 0),
        ("https://apple-id-verify-account.tk", 1),
        ("https://docs.python.org/3/", 0),
        ("https://microsoft-online-security-update.ga", 1),
        ("https://stackoverflow.com", 0),
        ("https://netflix-payment-update.biz", 1),
        ("https://www.google.com", 0),
        ("https://paypa1-verification.com", 1),
        ("https://amaz0n-account-verify.net", 1),
        ("https://secure-login-platform.com", 1),
        ("https://account-verification-service.net", 1),
    ]
    
    urls = [case[0] for case in test_cases]
    true_labels = [case[1] for case in test_cases]
    
    # Get probabilities
    probabilities = model.predict_proba(urls)[:, 1]
    
    # Find optimal threshold
    precision, recall, thresholds = precision_recall_curve(true_labels, probabilities)
    f1_scores = 2 * (precision * recall) / (precision + recall + 1e-8)
    optimal_idx = np.argmax(f1_scores)
    optimal_threshold = thresholds[optimal_idx]
    
    print("🎯 OPTIMAL CONFIDENCE THRESHOLDS")
    print("=" * 50)
    print(f"Optimal Decision Threshold: {optimal_threshold:.3f}")
    print(f"Max F1-Score: {f1_scores[optimal_idx]:.3f}")
    
    # Recommended thresholds for browser extension
    print("\n📱 RECOMMENDED BROWSER EXTENSION THRESHOLDS:")
    print(f"🔴 RED (Definite Phishing): > {0.85:.2f} confidence")
    print(f"🟡 YELLOW (Suspicious): {0.65:.2f} - {0.85:.2f} confidence") 
    print(f"🟢 GREEN (Definite Safe): < {0.35:.2f} confidence")
    print(f"⚪ GRAY (Needs Review): {0.35:.2f} - {0.65:.2f} confidence")
    
    return optimal_threshold

def test_confidence_categories():
    """Test how URLs fall into confidence categories"""
    
    model = joblib.load(MODEL_PATH)
    
    test_urls = [
        "https://paypal.com",
        "https://paypal-secure-login.com", 
        "https://github.com",
        "https://github-verification.com",
        "https://amazon.com",
        "https://amaz0n-account-verify.net",
        "https://google.com",
        "https://g00gle-security-update.com"
    ]
    
    print("\n🔍 CONFIDENCE CATEGORY TESTING")
    print("=" * 50)
    
    for url in test_urls:
        proba = model.predict_proba([url])[0]
        phishing_confidence = proba[1]
        
        if phishing_confidence > 0.85:
            category = "🔴 DEFINITE PHISHING"
        elif phishing_confidence > 0.65:
            category = "🟡 SUSPICIOUS" 
        elif phishing_confidence < 0.35:
            category = "🟢 DEFINITE SAFE"
        else:
            category = "⚪ NEEDS REVIEW"
            
        print(f"{category} ({phishing_confidence:.3f}) - {url}")

def update_browser_extension_logic():
    """Generate the optimized logic for your browser extension"""
    
    print("\n📝 UPDATED BROWSER EXTENSION LOGIC")
    print("=" * 50)
    
    extension_logic = """
    // ENHANCED CONFIDENCE LOGIC FOR BROWSER EXTENSION
    function getPhishingStatus(confidence) {
        if (confidence > 0.85) {
            return {
                status: "PHISHING",
                color: "red", 
                icon: "🔴",
                message: "Definite phishing site - avoid!",
                showWarning: true
            };
        } else if (confidence > 0.65) {
            return {
                status: "SUSPICIOUS", 
                color: "orange",
                icon: "🟡",
                message: "Suspicious site - proceed with caution",
                showWarning: true
            };
        } else if (confidence < 0.35) {
            return {
                status: "SAFE",
                color: "green",
                icon: "🟢", 
                message: "Verified safe site",
                showWarning: false
            };
        } else {
            return {
                status: "REVIEW_NEEDED",
                color: "gray", 
                icon: "⚪",
                message: "Uncertain - needs human review",
                showWarning: false
            };
        }
    }
    """
    
    print(extension_logic)

if __name__ == "__main__":
    optimal_threshold = optimize_thresholds()
    test_confidence_categories() 
    update_browser_extension_logic()