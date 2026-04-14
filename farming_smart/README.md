# Farming Smart — Frontend + Minimal Backend

This small scaffold provides a frontend that chains three model operations:

- Crop recommendation -> Fertilizer recommendation -> Yield prediction

Files added:

- `app.py` — Flask app with endpoints: `/predict_crop`, `/recommend_fertilizer`, `/predict_yield` and the UI at `/`.
- `templates/index.html` — Single-page UI.
- `static/app.js` — Client-side logic that calls endpoints sequentially.
- `requirements.txt` — minimal Python dependencies.

How to run (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000/` in your browser.

Notes:
- Put your trained model files in the `models/` folder. The app will try to load files named like `crop_recommendation.pkl`, `fertilizer_recommendation.pkl`, and `yield_prediction.pkl` (or with `.joblib`, `.sav`).
- If model files are not found or fail to load, the app uses simple fallback heuristics so the UI still functions.
