# Brain Tumor Detection Demo

Simple full-stack demo that mimics a brain tumor detector. The Flask backend authenticates users, accepts MRI images, and runs a lightweight heuristic model to classify tumor presence and stage (for demonstration only). The frontend is kept intentionally minimal and can be opened in any browser.

> ⚠️ **Disclaimer**
>
> The heuristic bundled with this project is *not* a medical device. It is intentionally simple so the project can run without extra downloads or GPU support. Never use the output for diagnosis or treatment.

## Features

- User registration and login using SQLite, Flask-Login and password hashing
- Image upload with basic validation (JPG/PNG/BMP up to 10 MB)
- Toy “prediction” pipeline written in NumPy + Pillow to emulate AI/ML inference
- Clean HTML/CSS interface with prediction summary and uploaded image preview

## Project Structure

```
mini/
├── app/
│   ├── __init__.py          # Flask app factory + configuration
│   ├── auth.py              # Authentication blueprint (login/register/logout)
│   ├── models.py            # SQLAlchemy models and user loader
│   ├── routes.py            # Dashboard and prediction routes
│   ├── tumor_model.py       # Heuristic tumor “predictor”
│   ├── static/style.css     # Styling
│   └── templates/           # Jinja templates for the UI
├── requirements.txt
├── run.py                   # Entry point (run with python run.py)
└── README.md
```

## Quick Start (Terminal Only)

```powershell
cd C:\Users\Lenovo\Desktop\mini
py -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Open `http://127.0.0.1:5000/` in a browser, register a user, and start uploading MRI images.

### Notes on the Heuristic Model

- The bundled `TumorStagePredictor` uses average brightness and contrast to return deterministic demo outputs.
- To plug in a real model, replace `app/tumor_model.py` with a loader for your trained weights (TensorFlow, PyTorch, ONNX, etc.). Ensure the new model exposes a `.predict_from_path(path)` method returning `has_tumor`, `stage`, and `confidence`.

### Resetting the Database

Delete the SQLite file and restart the server:

```powershell
Remove-Item -Force -Path .\instance\app.db
```

The schema will be recreated automatically on the next run.






