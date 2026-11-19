# AI Transportation System — Implementation Plan

## 1. Executive Summary & Project Objective
- **Project Name:** AI Transportation System (Intelligent Public Transit Occupancy & Seat Availability Platform)
- **Target Geography:** Warangal, Telangana, India (Kazipet – Hanamkonda – Warangal Tri-City corridor) alongside statewide TGSRTC GTFS data support.
- **Academic Context:** B.Tech 7th Semester Project (Natural Language Processing / Transportation Informatics).
- **Core Mission:** Provide passengers with clear, verified information regarding bus routes, schedules, dynamic passenger occupancy, ML-based seat availability forecasts, an NLP transportation assistant, and proactive crowding alerts before a bus arrives at their stop.
- **Primary Passenger Queries Addressed:**
  1. *Will I get a seat on the next bus?*
  2. *How many seats are available on BUS101?*
  3. *What is the predicted occupancy at stop C?*
  4. *Which bus has better seat availability?*
- **Data Integrity & Provenance Guarantee:** Strictly differentiate official static GTFS timetable schedules, simulated event histories, and machine learning predictions. Never misrepresent static timetables as live GPS feeds.

---

## 2. System Architecture

```
+-----------------------------------------------------------------------------------+
|                           Modern Responsive Frontend                              |
|   (React 18 + Vite + Lucide Icons + Modern Glassmorphic Dashboard Design)         |
|   - Real-time Corridor Visualizer & Stop Browser                                  |
|   - Live Bus Occupancy & Seat Availability Gauges                                 |
|   - Interactive Ticket Machine / Passenger Event Simulator                        |
|   - NLP RAG Transportation Chatbot with Provenance Badges                         |
|   - Proactive In-App Crowding & Low-Seat Notification Center                      |
+-----------------------------------------+-----------------------------------------+
                                          | REST JSON API
+-----------------------------------------v-----------------------------------------+
|                               FastAPI Backend                                     |
|   - GTFS Ingestion & Route/Stop Query Engine (SQLite + Indexing)                  |
|   - Dynamic Passenger Occupancy Service (FIFO Ledger, Capacity Checking)          |
|   - Ticket Machine / Passenger Flow Simulation Engine                             |
|   - ML Inference Engine (Upcoming Stop Occupancy & Seat Availability Predictor)   |
|   - NLP Pipeline (Rule-based Intent Classifier + Fuzzy Entity Extraction)         |
|   - Database-backed RAG Retrieval Engine & Grounded Answer Synthesis              |
|   - Notification Service (Threshold Alerts & Duplicate Filtering)                 |
+-------------------+-----------------------------------+---------------------------+
                    |                                   |
+-------------------v---------------+   +---------------v---------------------------+
|          SQLite Database          |   |          Machine Learning Engine          |
|  - routes, stops, trips, times    |   |  - Feature Pipeline (Prior Occupancy,     |
|  - buses, occupancy_events        |   |    Stop Delta, Hour, Peak, Day, Weekend)  |
|  - occupancy_snapshots            |   |  - RandomForestRegressor vs Naive Baseline|
|  - notifications, system_metadata |   |  - Artifacts: .joblib model & metrics.json|
+-----------------------------------+   +-------------------------------------------+
```

---

## 3. Technology Stack & Environment

| Layer | Component | Technology | Role & Notes |
|---|---|---|---|
| **Frontend** | Framework | React 18 + Vite | Modular single-page app, fast HMR, responsive |
| **Frontend** | Icons & UI | Lucide-React + CSS3 | Accessible semantic design system, theme tokens |
| **Backend** | Framework | FastAPI + Uvicorn | High-performance asynchronous Python REST API |
| **Database** | Storage & ORM | SQLite + SQLAlchemy | Lightweight, ACID-compliant, zero external daemon |
| **Data Processing** | Ingestion | Pandas + NumPy | Fast CSV parsing, GTFS normalization & indexing |
| **Machine Learning**| Regressor | Scikit-Learn | RandomForestRegressor, MAE/RMSE evaluation, joblib |
| **NLP & RAG** | Parsing & Search | Custom NLP Pipeline | Intent detection, regex/fuzzy entity matching, DB retrieval |
| **LLM Adapter** | Synthesizer | Grounded Template Engine | 100% deterministic fallback; optional API router |
| **Testing** | QA | Pytest + Vite Build | Automated unit, integration, simulation & build tests |

---

## 4. Work Breakdown Structure & Milestones

### Milestone 1: Environment Setup & Dataset Ingestion
- [x] Workspace inspection, Git repository initialization, `.gitignore`, `.env.example`.
- [ ] Implement robust TGSRTC GTFS parser (`routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`).
- [ ] Curate authentic Warangal Tri-City transit corridor (Kazipet, NIT, Subedari, Hanamkonda, Bhadrakali, Mulugu X, KU Gate, MGM, Warangal Station, Fort Warangal) with authentic Telangana TS03 fleet registration.
- [ ] Initialize SQLite database with indexed tables and metadata provenance tracking.

### Milestone 2: Dynamic Bus Occupancy & Ticket Simulator
- [ ] Implement Occupancy Ledger formula:
  $$\text{Current Occupancy} = \text{Previous Occupancy} + \text{Boarded} - \text{Alighted}$$
  $$\text{Available Seats} = \max(0, \text{Bus Capacity} - \text{Current Occupancy})$$
- [ ] Enforce business rules: non-negative counts, impossible alighting prevention, idempotent duplicate rejection.
- [ ] Implement configurable passenger simulation engine (Poisson/Peak-hour commuter profiles).
- [ ] Build snapshot ledger recording chronological transitions and crowding tiers.

### Milestone 3: Machine Learning Model Development & Benchmarking
- [ ] Engineer commuter feature vectors: `prior_occupancy`, `bus_capacity`, `stop_sequence_delta`, `target_stop_encoded`, `hour_of_day`, `is_peak_hour`, `day_of_week`, `is_weekend`.
- [ ] Train `RandomForestRegressor` and benchmark against a naive historical/prior-occupancy baseline.
- [ ] Ensure strict train/test split to prevent data leakage.
- [ ] Verify MAE and RMSE metrics show clear performance gains over naive baseline.
- [ ] Persist model artifacts (`occupancy_predictor.joblib` and `model_metrics.json`) with automated runtime loading and fallback.

### Milestone 4: Backend REST APIs
- [ ] `GET /api/health`: Health status, dataset stats, region, and metadata.
- [ ] `GET /api/routes`: Route listing, filterable by region, search query.
- [ ] `GET /api/stops`: Stop listing, geolocation, fuzzy search.
- [ ] `GET /api/schedules`: Scheduled timetable queries for trips and stops.
- [ ] `GET /api/buses/{bus_id}/occupancy`: Real-time occupancy, available seats, crowding classification.
- [ ] `POST /api/buses/{bus_id}/events`: Submit boarding/alighting events with strict validation.
- [ ] `POST /api/buses/{bus_id}/simulate`: Run simulator events to advance bus state along route.
- [ ] `GET /api/buses/{bus_id}/prediction`: Predict occupancy at upcoming stops using ML model.
- [ ] `POST /api/chat`: NLP Assistant query endpoint with grounded RAG context.
- [ ] `GET /api/notifications`: Retrieve active passenger notifications and crowding alerts.

### Milestone 5: NLP Assistant & Database RAG
- [ ] Intent classification: `seat_availability`, `occupancy_prediction`, `current_occupancy`, `schedule_lookup`, `route_lookup`, `stop_lookup`, `alternative_bus`, `general_help`.
- [ ] Entity extraction: bus IDs, routes, stops (exact & fuzzy matching), and temporal cues.
- [ ] Grounded RAG query synthesizer pulling verified database facts.
- [ ] Zero-hallucination deterministic template synthesizer working without external API keys.
- [ ] Optional LLM API hook (OpenAI / Gemini) with graceful fallback.

### Milestone 6: Frontend Development
- [ ] React 18 + Vite application with responsive CSS design tokens.
- [ ] Corridor Overview & Interactive Bus Fleet Cards.
- [ ] Seat Availability Gauge with color-coded crowding tiers.
- [ ] Live Simulator Panel for testing passenger boarding/alighting.
- [ ] AI Transportation Assistant Chatbot with suggested query chips and provenance tags.
- [ ] In-App Notification Center with real-time alerts.

### Milestone 7: Testing, Verification & Documentation
- [ ] Comprehensive Pytest suite covering all services, models, endpoints, and validation rules.
- [ ] Frontend build verification (`npm run build`).
- [ ] Complete documentation: `README.md`, `ARCHITECTURE.md`, `DATASET.md`, `API.md`, `ML_METHODOLOGY.md`, `TESTING.md`.
