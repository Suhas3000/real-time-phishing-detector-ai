# real-time-phish-ai# Real-Time-Phish-AI


Realtime phishing URL detection with ML, a FastAPI backend, and a Chrome extension + React dashboard.


## Features
- URL-based feature extraction (length, tokens, WHOIS, DNS, entropy, etc.)
- ML models (RandomForest/XGBoost) with evaluation and versioning
- FastAPI prediction endpoint
- Chrome extension to warn users in-browser
- Dashboard to view prediction history and metrics
- Threat feed integration (PhishTank/OpenPhish/URLhaus)


## Quickstart (dev)


1. Clone the repo
```bash
git clone https://github.com/<Suhas3000>/real-time-phish-ai.git
cd real-time-phish-ai

# real-time-phish-ai

Real-time phishing detector — a multi-component project containing:
- `extension/` — browser extension for detecting phishing in real time
- `api/` — backend API to score URLs and deliver model predictions
- `ml/` — model training and inference code, datasets, and utilities
- `dashboard/` — admin or monitoring dashboard
- `scripts/` — helper scripts and local tooling

## Quick summary
This repo aims to detect phishing sites in real time (browser extension + API + ML). The extension collects minimal URL/context metadata, queries the API, and displays a risk score/label to the user. The ML folder contains training pipelines and exported models used by the API.

## Quickstart (local)
> Assumes you run commands from repo root: `D:\PROJECTS\real-time-phish-ai\real-time-phish-ai`

1. Create and activate virtualenv (Windows PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
