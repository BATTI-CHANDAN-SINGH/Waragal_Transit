# AI Transportation System — Warangal Smart Transit Platform

An intelligent public bus transit occupancy tracking, seat forecasting, and NLP assistant platform built for **Warangal, Telangana, India** (Kazipet – Hanamkonda – Warangal Tri-City Transit Corridor) and powered by the official **TGSRTC Open Data GTFS** feed.

---

## 1. Project Objective & Core Problem Solved

Passengers waiting at bus stops across Warangal frequently face uncertainty: *Is the approaching bus overcrowded? Will I get a seat, or will I be forced to stand? Should I take an alternative bus?*

This system provides verified, real-time and forecasted answers to key passenger inquiries:
- **"Will I get a seat on the next bus?"**
- **"How many seats are available on BUS101?"**
- **"What is the predicted occupancy at Hanamkonda Bus Station?"**
- **"Which bus has better seat availability?"**

---

## 2. Key Capabilities & Engineering Highlights

1. **Official GTFS Feed Ingestion:**
   - Ingests official TGSRTC static GTFS files (`routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`).
   - Indexes **4,719 stops**, **1,505 routes**, **1,500 trips**, and **41,776 stop times** in a lightweight SQLite database.
   - Curates the authentic **Warangal Tri-City Transit Corridor** (Kazipet Junction, NIT Warangal, Subedari, Hanamkonda Bus Station, Bhadrakali Temple, Mulugu X Road, Kakatiya University, MGM Hospital, Warangal Railway Station, Fort Warangal) with authentic Telangana **TS03** fleet registrations.

2. **Mathematical Dynamic Occupancy Tracking:**
   $$\text{Current Occupancy} = \text{Previous Occupancy} + \text{Boarded} - \text{Alighted}$$
   $$\text{Available Seats} = \max(0, \text{Capacity} - \text{Current Occupancy})$$
   - Validates passenger counts ($>= 0$), prevents impossible alighting ($\text{alighted} \le \text{current}$), and enforces idempotency through UUID event deduplication.
   - Includes an interactive **Ticket Machine Simulator** modeling peak-hour and off-peak commuter distributions.

3. **Machine Learning Upcoming-Stop Forecaster:**
   - Predicts occupancy at upcoming stops using a `RandomForestRegressor(100 trees, max_depth=12)`.
   - Outperforms naive carry-forward baseline with a **53.41% reduction in MAE** (4.424 vs 9.496 passengers) and **53.84% reduction in RMSE** (5.762 vs 12.482).
   - Generates empirical confidence scores from ensemble tree consensus and provides safe fallback heuristics.

4. **NLP Transportation Assistant with Grounded RAG:**
   - Intent classifier and Named Entity Recognition (NER) pipeline parsing bus IDs, routes, stop landmarks, and times.
   - Grounds every response in actual database records. Zero hallucination.
   - Operates 100% deterministically without requiring external API keys, with optional configurable LLM integration.

5. **Modern Responsive React Frontend:**
   - Glassmorphic, dark-mode transit console built with React 18, Vite, and Lucide icons.
   - Live visual progress meters with color-coded crowding tiers (Low, Moderate, High, Full).
   - In-app notification center for high-crowding and low-seat warnings.
   - Clear data provenance badges (`OFFICIAL_GTFS`, `WARANGAL_REGIONAL_SAMPLE`, `SIMULATED_TICKET_MACHINE`, `ML_SIMULATION_CALIBRATED`).

---

## 3. Technology Stack

- **Frontend:** React 18, Vite, Lucide-React, Modern CSS3
- **Backend:** Python 3.11, FastAPI, Pydantic v2, Uvicorn
- **Database:** SQLite, SQLAlchemy ORM with multi-column indexing
- **Data Engineering:** Pandas, NumPy
- **Machine Learning:** Scikit-Learn (`RandomForestRegressor`), Joblib
- **NLP / RAG:** Rule-based Intent Classifier, Regex/Synonym Entity Matcher, SQLite RAG Grounder
- **Testing:** Pytest, HTTPX, Vite Build Verification

---

## 4. Quick Start Guide (Windows 11)

### 4.1 Prerequisites
- Python 3.11+ installed
- Node.js (v18+) and npm installed

### 4.2 Clone / Open Workspace
```powershell
cd "d:\General\7th Sem 2025-26\Natural Language Processing (NLP)\AI_Transportation"
```

### 4.3 Setup Python Backend
```powershell
# Install Python dependencies
pip install -r requirements.txt

# Ingest TGSRTC GTFS dataset & seed Warangal corridor (if data/transit.sqlite is not present)
python -m backend.app.gtfs_ingestion

# Train and benchmark ML occupancy predictor
python -m backend.app.ml_predictor
```

### 4.4 Run Backend Server
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- API Health Status: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

### 4.5 Run Frontend Dashboard
Open a second PowerShell terminal:
```powershell
cd frontend
npm run dev
```
Open your browser at [http://localhost:5173](http://localhost:5173).

---

## 5. Running Automated Tests

### 5.1 Run Backend Pytest Suite
```powershell
python -m pytest tests/test_backend.py -v
```
*Executes 15 comprehensive unit and integration tests covering database seeding, occupancy formulas, validation rules, ML inference, NLP intent/entity extraction, grounded answer synthesis, and all REST endpoints.*

### 5.2 Run Frontend Build Test
```powershell
npm --prefix frontend run build
```
*Compiles and bundles the production React application with Vite.*

---

## 6. Project Documentation Index

- [docs/IMPLEMENTATION_PLAN.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/IMPLEMENTATION_PLAN.md) — Architectural roadmap and work breakdown.
- [docs/PROJECT_STATUS.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/PROJECT_STATUS.md) — Detailed milestone tracking and component completion status.
- [docs/ARCHITECTURE.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/ARCHITECTURE.md) — System architecture diagram and module interactions.
- [docs/DATASET.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/DATASET.md) — GTFS dataset structure, Warangal corridor landmarks, and data provenance.
- [docs/API.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/API.md) — Complete REST API endpoint reference and JSON schemas.
- [docs/ML_METHODOLOGY.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/ML_METHODOLOGY.md) — Feature engineering, training split, benchmark comparison, and evaluation metrics.
- [docs/TESTING.md](file:///d:/General/7th%20Sem%202025-26/Natural%20Language%20Processing%20(NLP)/AI_Transportation/docs/TESTING.md) — QA verification report and test execution results.

---

## 7. License & Academic Attribution
Developed as a B.Tech Capstone Project in Natural Language Processing & Intelligent Transportation Systems.
Data source: Telangana State Road Transport Corporation (TGSRTC) Open Data Feed.
