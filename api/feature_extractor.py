# api/feature_extractor.py - CRITICAL FIX FOR LEGITIMATE BRANDS
from urllib.parse import urlparse
import math
import re

def url_entropy(s: str) -> float:
    if len(s) == 0:
        return 0.0
    prob = [float(s.count(c)) / len(s) for c in set(s)]
    return -sum([p * math.log(p, 2) for p in prob if p > 0])

def extract_features(url: str) -> dict:
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    features = {}
    
    # Basic URL features
    features["length"] = len(url)
    features["num_dots"] = url.count(".")
    features["has_https"] = int(parsed.scheme == "https")
    features["entropy"] = url_entropy(url)
    
    # Number of subdomains
    try:
        features["num_subdomains"] = len(domain.split("."))
    except:
        features["num_subdomains"] = 0
    
    # === CRITICAL FIX: IMPROVED BRAND DETECTION ===
    
    # Character distribution features
    features["digit_ratio"] = len(re.findall(r'\d', url)) / len(url) if url else 0
    features["special_char_ratio"] = len(re.findall(r'[^a-zA-Z0-9.-]', url)) / len(url) if url else 0
    
    # URL structure analysis
    features["path_len"] = len(parsed.path) if parsed.path else 0
    features["query_len"] = len(parsed.query) if parsed.query else 0
    features["fragment_len"] = len(parsed.fragment) if parsed.fragment else 0
    
    # === ENHANCED BRAND IMPERSONATION DETECTION ===
    brands = ['paypal', 'microsoft', 'apple', 'google', 'amazon', 'facebook', 
              'netflix', 'bank', 'security', 'login', 'verify', 'account']
    
    features["brand_in_domain"] = 0
    features["legitimate_brand_subdomain"] = 0  # NEW FEATURE
    
    # Check for legitimate brand subdomains (like skills.google.com)
    legitimate_brand_domains = [
        'google.com', 'microsoft.com', 'apple.com', 'github.com', 
        'amazon.com', 'facebook.com', 'netflix.com', 'paypal.com'
    ]
    
    for brand_domain in legitimate_brand_domains:
        if domain.endswith(brand_domain):
            features["legitimate_brand_subdomain"] = 1
            break
    
    # Only flag as brand impersonation if it's NOT a legitimate subdomain
    for brand in brands:
        if brand in domain and not domain.endswith(f'.{brand}.com') and features["legitimate_brand_subdomain"] == 0:
            features["brand_in_domain"] = 1
            break
    
    # Suspicious TLD detection
    suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.xyz', '.top', '.club', '.gq']
    features["suspicious_tld"] = 1 if any(domain.endswith(tld) for tld in suspicious_tlds) else 0
    
    # Domain length features
    features["domain_len"] = len(domain)
    
    # Hyphen count
    features["num_hyphens"] = domain.count('-')
    
    # @ symbol detection
    features["has_at_symbol"] = 1 if '@' in url else 0
    
    # Cybersecurity domain whitelist
    cybersecurity_domains = [
        'hackthebox.com', 'tryhackme.com', 'cybrary.it', 'rangeforce.com',
        'sans.org', 'offensive-security.com', 'pentesteracademy.com',
        'securitytube.net', 'coursera.org', 'udemy.com', 'pluralsight.com'
    ]
    features["is_cybersecurity_domain"] = 1 if any(cyber_domain in domain for cyber_domain in cybersecurity_domains) else 0
    
    # Legitimate subdomain patterns
    legitimate_subdomains = ['academy', 'learn', 'training', 'courses', 'education', 
                           'university', 'school', 'docs', 'support', 'help', 'blog',
                           'skills', 'developers', 'cloud', 'console', 'myaccount']  # ADDED skills
    features["has_legitimate_subdomain"] = 1 if any(sub in domain for sub in legitimate_subdomains) else 0
    
    # Established domains
    established_domains = ['hackthebox.com', 'tryhackme.com', 'sans.org', 'offensive-security.com']
    features["is_established_domain"] = 1 if any(est_domain in domain for est_domain in established_domains) else 0
    
    # === NEW: GOOGLE SPECIFIC PROTECTION ===
    google_domains = [
        'google.com', 'gmail.com', 'youtube.com', 'drive.google.com', 
        'docs.google.com', 'sites.google.com', 'classroom.google.com',
        'skills.google.com', 'developers.google.com', 'cloud.google.com'
    ]
    features["is_google_domain"] = 1 if any(google_domain in domain for google_domain in google_domains) else 0
    
    # Placeholder values
    features["age_days"] = -1
    features["a_count"] = 0
    features["has_mx"] = 0
    
    return features