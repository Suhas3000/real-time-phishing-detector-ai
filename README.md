#  Real-Time Phishing Detector AI 🔗

An AI-powered system that detects phishing websites instantly using a Chrome extension, machine learning models, and a backend API. It analyzes URLs in real time and alerts users with accurate risk scores to prevent phishing attacks while browsing.


##  Features
- Real-time URL scanning through a Chrome extension  
- ML-based phishing classification  
- Fast backend API for URL scoring  
- Clean and simple UI for live alerts  
- Dataset preprocessing and model training scripts  

## 🧩 Project Structure
```
real-time-phishing-detector-ai
│── extension/   # Chrome extension UI + URL scanner
│── api/         # Backend API for model inference
│── ml/          # Machine learning models + training scripts
│── scripts/     # Dataset processing tools
```

## ⚙️ Setup

### Backend
```bash
git clone https://github.com/Suhas3000/real-time-phishing-detector-ai.git
cd real-time-phishing-detector-ai
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Run API:
```bash
cd api
uvicorn main:app --reload
```

### Chrome Extension
1. Open `chrome://extensions/`  
2. Enable **Developer Mode**  
3. Click **Load Unpacked**  
4. Select the `extension/` folder  

---

## Train Model
```bash
cd ml
python train_final_tuned.py
```

---

## 📜 License
MIT License

---

## ⭐ Support  
If you find this project useful, please give it a ⭐ on GitHub!

