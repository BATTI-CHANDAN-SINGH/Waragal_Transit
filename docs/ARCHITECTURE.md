# AI Transportation System — System Architecture

**Project:** Intelligent Public Bus Occupancy, Seat Availability Forecasting & NLP Assistant  
**Location:** Warangal, Telangana, India (Kazipet – Hanamkonda – Warangal Tri-City Transit Corridor)  
**Target Platform:** Windows 11 / Multi-platform Python & Node.js

---

## 1. High-Level Architecture Diagram

```
+-----------------------------------------------------------------------------------------+
|                                    PRESENTATION LAYER                                   |
|                             React 18 + Vite Single Page App                             |
|  - Real-time Fleet Telemetry Dashboard & Seat Meter Gauges                             |
|  - Interactive Ticket Machine / Passenger Transition Simulator                          |
|  - Machine Learning Upcoming-Stop Occupancy Forecaster UI                              |
|  - Corridor Route Visualizer & GTFS Stop Sequence Browser                               |
|  - NLP Transportation Assistant (Chatbot with Provenance Badges)                        |
|  - In-App Crowding & Low-Seat Notification Center                                       |
+--------------------------------------------+--------------------------------------------+
                                             | REST / JSON APIs (HTTP Port 8000)
+--------------------------------------------v--------------------------------------------+
|                                   APPLICATION LAYER                                     |
|                             FastAPI Web Service (Python 3.11)                           |
|  - /api/health          : System health, region, dataset metadata                       |
|  - /api/routes          : Search and list transit routes (Warangal & TGSRTC)           |
|  - /api/stops           : Search and locate transit stops with coordinates             |
|  - /api/schedules       : GTFS planned timetables & sequence departures                 |
|  - /api/buses           : Real-time active bus fleet occupancy & vacant seats          |
|  - /api/buses/{id}/events : Validated passenger boarding/alighting transitions          |
|  - /api/buses/{id}/simulate : Gaussian/Poisson ticket machine commuter simulation       |
|  - /api/buses/{id}/prediction : ML Random Forest upcoming-stop occupancy forecast      |
|  - /api/chat            : NLP intent classifier, entity parser, database RAG, LLM adapter|
|  - /api/notifications   : Proactive crowding alerts and low-seat warnings               |
+--------------------+---------------------------------------+----------------------------+
                     |                                       |
+--------------------v-------------------+   +---------------v----------------------------+
|               DATA LAYER               |   |            MACHINE LEARNING                |
|        SQLite Relational Database      |   |        Scikit-Learn Random Forest          |
|  - routes (1,505 routes)               |   |  - Prior Occupancy & Delta Stop Features   |
|  - stops (4,719 stops)                 |   |  - Peak Hour & Day of Week Flags           |
|  - trips (1,500 trips)                 |   |  - Model MAE: 4.424 vs Baseline MAE: 9.496 |
|  - stop_times (41,776 entries)         |   |  - 53.41% MAE Improvement over Baseline    |
|  - buses (TS03 fleet)                  |   |  - Artifacts: .joblib & metrics.json       |
|  - occupancy_events (FIFO ledger)      |   +--------------------------------------------+
|  - occupancy_snapshots                 |
|  - notifications & system_metadata     |
+----------------------------------------+
```

---

## 2. Core Subsystems

### 2.1 GTFS Ingestion & Spatial Corridors (`backend/app/gtfs_ingestion.py`)
- Ingests official TGSRTC Open Data GTFS files (`routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`).
- Enforces data integrity: assigns official provenance `OFFICIAL_GTFS` to statewide records and `WARANGAL_REGIONAL_SAMPLE` to the curated Warangal Tri-City corridor.
- Populates indexed SQLite tables for fast geospatial and text querying.

### 2.2 Dynamic Occupancy Tracking Service (`backend/app/occupancy_service.py`)
- Implements the mathematical ledger formula:
  $$\text{Current Occupancy} = \text{Previous Occupancy} + \text{Boarded} - \text{Alighted}$$
  $$\text{Available Seats} = \max(0, \text{Capacity} - \text{Current Occupancy})$$
- Validates constraints:
  - Non-negative boarded and alighted inputs ($>= 0$).
  - Impossible alighting rejection ($\text{alighted} \le \text{current\_occupancy}$).
  - Duplicate event rejection via UUID idempotency key checking.
- Auto-generates proactive notifications when crowding exceeds 75% or available seats fall below 5.

### 2.3 Ticket Machine Simulator (`backend/app/simulator.py`)
- Simulates realistic passenger flow when physical ticketing hardware telemetry is unavailable.
- Uses Gaussian/Poisson distributions weighted by landmark profile (e.g. higher boarding at Kazipet Railway Station, heavy turnover at NIT Warangal, massive interchange at Hanamkonda Bus Station).
- Supports peak-hour surges (+60% commuter traffic).

### 2.4 Machine Learning Forecaster (`backend/app/ml_predictor.py`)
- Predicts occupancy at upcoming stops ahead of arrival.
- Features: `prior_occupancy`, `bus_capacity`, `stop_sequence_delta`, `target_stop_encoded`, `hour_of_day`, `is_peak_hour`, `day_of_week`, `is_weekend`.
- Algorithm: `RandomForestRegressor(n_estimators=100, max_depth=12)`.
- Benchmark: Evaluated against a naive prior-occupancy carry-forward baseline with zero data leakage.

### 2.5 NLP Intent & Grounded RAG Assistant (`backend/app/nlp_assistant.py`)
- Multilingual and domain-aware rule parser for intents: `seat_availability`, `current_occupancy`, `predicted_occupancy`, `alternative_bus`, `schedule_lookup`, `route_lookup`, `stop_lookup`, `general_help`.
- Named Entity Recognition extracts Bus IDs (e.g., `TS03-Z-101`), Route numbers (`101`), Stop landmarks (`NIT Warangal`, `Kazipet`, `Hanamkonda`), and times.
- Grounds answers strictly in verified database tables and ML model predictions. Zero hallucination.
- Provides 100% deterministic fallback without requiring an external API key.

### 2.6 Modern Responsive Frontend (`frontend/src/`)
- Built with React 18, Vite, and Lucide Icons.
- Live progress meters color-coded by crowding severity: Low (<45%), Moderate (45-75%), High (75-95%), Full (>=95%).
- Interactive controls for simulating stop transitions and forecasting seat chances.
