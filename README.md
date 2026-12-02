# BrandCraft – Generative AI Powered Branding Automation System

[![Live Demo](https://img.shields.io/badge/Live%20Demo-brandcraft--backend--4ujb.onrender.com-d81b60?style=for-the-badge)](https://brandcraft-backend-4ujb.onrender.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://brandcraft-backend-4ujb.onrender.com/docs)
[![Gemini AI](https://img.shields.io/badge/Gemini%20AI-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)

> **Live Application:** [https://brandcraft-backend-4ujb.onrender.com](https://brandcraft-backend-4ujb.onrender.com)  
> **Interactive API Docs (Swagger):** [https://brandcraft-backend-4ujb.onrender.com/docs](https://brandcraft-backend-4ujb.onrender.com/docs)  
> **1-Click Demo Account:** Click **✨ Quick Demo Sign In** on the login page (`demo@brandcraft.ai` / `Demo@1234`), or create a new account.

BrandCraft is a full-stack AI branding platform designed to help startups, entrepreneurs, creators, and small businesses build a complete brand identity in one place. It combines a Glassmorphism Single Page Application (SPA) frontend with a FastAPI backend, SQLAlchemy database persistence, Pillow/ReportLab asset rendering, and Gemini AI integration with a resilient multilingual fallback engine.

---

## Key Features
1. **User Authentication & Demo Access**: JWT-based authentication, password hashing, email verification & password-reset endpoints, plus a one-click **Quick Demo Sign In** (`demo@brandcraft.ai` / `Demo@1234`) and auto-activated local/demo registration when SMTP is unconfigured.
2. **Multilingual Brand Name Generator**: Generates unique brand names, meanings, taglines, and domain suggestions across 20+ languages using **Gemini API**, with an automatic local multilingual fallback engine.
3. **AI Logo Concept Generator**: Creates batches of vector-inspired procedural emblem logos using **Pillow** (custom color palettes, hex picker, dark/light variants, typography scaling) with PNG, JPEG, and print-ready PDF Identity Sheet exports via **ReportLab**.
4. **Content Automation Studio**: Generates slogans, brand stories, product descriptions, social media captions, ad copies, and email marketing templates with one-click clipboard copy.
5. **Sentiment Radar**: Lexicon- and phrase-based customer review analyzer with negation/intensifier handling, SVG circular gauge chart, emotion detection (Happy, Satisfied, Excited, Frustrated, Angry), and keyword extraction.
6. **BrandCraft AI Assistant**: Domain-scoped branding & marketing chatbot with persistent conversation history and follow-up context support.

---

## Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic, Python-JOSE (JWT), `httpx`
- **AI Engine:** Google Gemini API (`gemini-2.5-flash-lite` / `gemini-2.5-flash` / `gemini-2.0-flash`) with automatic offline/fallback generators
- **Asset Generation & Exports:** Pillow (PNG/JPEG emblem rendering), ReportLab (PDF brand identity sheets)
- **Frontend:** Vanilla HTML5, CSS3 (Glassmorphism + Light/Dark themes), ES6+ JavaScript SPA
- **Database:** SQLite (SQLAlchemy ORM) with ephemeral-disk self-healing for generated logo assets
- **Testing & Deployment:** `unittest` + FastAPI `TestClient`, Render (`render.yaml`), Docker (`Dockerfile`)

---

## Project Structure

```text
BrandCraft-GenAI/
├── main.py                  # Root ASGI entrypoint (`uvicorn main:app`)
├── requirements.txt         # Root requirements (`-r backend/requirements.txt`)
├── render.yaml              # Render one-click Blueprint config
├── Procfile                 # Process command for PaaS hosts
├── Dockerfile               # Container build for HF Spaces / Railway / Docker
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth_router.py
│   │   │   ├── generator_router.py
│   │   │   ├── logo_router.py
│   │   │   ├── content_router.py
│   │   │   ├── sentiment_router.py
│   │   │   └── assistant_router.py
│   │   ├── assets/fonts/DejaVuSans.ttf
│   │   ├── auth.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── gemini_client.py
│   │   ├── mail.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── uploads/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
└── tests/
    ├── test_enhancements.py
    └── test_api_e2e.py
```

---

## Local Setup & Run

### 1. Create Virtual Environment & Install Dependencies
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

pip install -r backend/requirements.txt
```

### 2. Environment Variables (Optional)
Copy `backend/.env.example` to `backend/.env` and optionally add your `GEMINI_API_KEY`.
If no API key is configured, BrandCraft runs in **graceful fallback mode** so every feature works reliably without external credentials.

### 3. Start the Server
From the repository root:
```bash
uvicorn main:app --reload
```
Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

### 4. Run Tests
```bash
python -m unittest discover -s tests -v
```

---

## Deployment

- **Render**: Connect this repository on [Render](https://render.com) — `render.yaml` configures build (`pip install -r backend/requirements.txt`), start (`uvicorn main:app --host 0.0.0.0 --port $PORT`), and `/health` check automatically.
- **Docker / Hugging Face Spaces / Railway**: Uses the included `Dockerfile` (`uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860}`).
