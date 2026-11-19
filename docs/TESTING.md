# AI Transportation System — Testing & QA Report

## 1. Test Suite Overview
Automated verification covers the entire stack across:
1. **GTFS Ingestion & Database Operations:** Table creation, foreign keys, and Warangal corridor seeding.
2. **Occupancy Mathematical Calculations:** FIFO transitions, seated capacity bounds, and crowding classification.
3. **Data Integrity & Validation Rules:** Rejection of negative numbers, impossible alighting events, and duplicate idempotency keys.
4. **Machine Learning Model Inference:** Bounded prediction ranges, confidence scores, and benchmark comparison over naive baseline.
5. **NLP & Grounded RAG Assistant:** Intent classification, entity extraction, and database-grounded response synthesis.
6. **REST API Endpoints:** HTTP route handlers, status codes, and Pydantic schema validation.
7. **Frontend Production Build:** Vite asset bundling, TypeScript/JSX compilation, and CSS validation.

---

## 2. Test Execution Commands

### Execute Backend Pytest Suite
```powershell
python -m pytest tests/test_backend.py -v
```

### Execute Frontend Production Build Test
```powershell
npm --prefix frontend run build
```

---

## 3. Test Cases & Results

| # | Test Case Identifier | Component Tested | Expected Behavior | Status |
|---|---|---|---|---|
| 1 | `test_database_and_stops_seeded` | Database / GTFS | 10+ Warangal corridor stops, 6 active buses, and TGSRTC routes seeded | **PASSED** |
| 2 | `test_occupancy_formula_and_ledger` | Occupancy Service | `Occ = Prev + Board - Alight`, Available Seats calculated correctly | **PASSED** |
| 3 | `test_occupancy_validation_negative_counts` | Validation | Reject negative boarded (<0) or alighted (<0) counts with ValueError | **PASSED** |
| 4 | `test_occupancy_validation_impossible_alighting` | Validation | Reject alighting more passengers than currently onboard | **PASSED** |
| 5 | `test_occupancy_duplicate_event_rejection` | Idempotency | Reject duplicate event IDs with ValueError | **PASSED** |
| 6 | `test_ml_predictor_inference` | Machine Learning | Return predicted occupancy, seats, and confidence score within physical limits | **PASSED** |
| 7 | `test_ml_metrics_comparison` | Machine Learning | Verify Model MAE < Baseline MAE (4.424 vs 9.496) and RMSE < Baseline RMSE | **PASSED** |
| 8 | `test_nlp_intent_and_entity_extraction` | NLP Pipeline | Accurately detect seat availability, schedule, occupancy, and bus/stop entities | **PASSED** |
| 9 | `test_nlp_grounded_answer_synthesis` | Grounded RAG | Answer synthesized with grounded database facts and provenance tags | **PASSED** |
| 10 | `test_api_health_endpoint` | REST API | Returns status 200, healthy status, and Warangal dataset counts | **PASSED** |
| 11 | `test_api_routes_and_stops` | REST API | Returns status 200, filterable route list, and stop details | **PASSED** |
| 12 | `test_api_bus_occupancy_and_prediction` | REST API | Returns status 200, live bus occupancy, and upcoming stop forecast | **PASSED** |
| 13 | `test_api_chat_endpoint` | REST API | Returns status 200, intent, entities, and grounded answer | **PASSED** |
| 14 | `test_api_simulation_endpoint` | REST API | Returns status 200, simulated transitions with valid `bus_id` in schema | **PASSED** |
| 15 | `test_api_notifications_endpoint` | REST API | Returns status 200, list of in-app passenger alerts | **PASSED** |
| 16 | `frontend_build_test` | React / Vite | Transform 1,576 modules and produce optimized static assets in `dist/` | **PASSED** |

---

## 4. Verified Execution Logs

### Backend Execution Output:
```
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-8.3.4, pluggy-1.6.0
rootdir: D:\General\7th Sem 2025-26\Natural Language Processing (NLP)\AI_Transportation
collected 15 items

tests/test_backend.py::test_database_and_stops_seeded PASSED             [  6%]
tests/test_backend.py::test_occupancy_formula_and_ledger PASSED          [ 13%]
tests/test_backend.py::test_occupancy_validation_negative_counts PASSED  [ 20%]
tests/test_backend.py::test_occupancy_validation_impossible_alighting PASSED [ 26%]
tests/test_backend.py::test_occupancy_duplicate_event_rejection PASSED   [ 33%]
tests/test_backend.py::test_ml_predictor_inference PASSED                [ 40%]
tests/test_backend.py::test_ml_metrics_comparison PASSED                 [ 46%]
tests/test_backend.py::test_nlp_intent_and_entity_extraction PASSED      [ 53%]
tests/test_backend.py::test_nlp_grounded_answer_synthesis PASSED         [ 60%]
tests/test_backend.py::test_api_health_endpoint PASSED                   [ 66%]
tests/test_backend.py::test_api_routes_and_stops PASSED                  [ 73%]
tests/test_backend.py::test_api_bus_occupancy_and_prediction PASSED      [ 80%]
tests/test_backend.py::test_api_chat_endpoint PASSED                     [ 86%]
tests/test_backend.py::test_api_simulation_endpoint PASSED               [ 93%]
tests/test_backend.py::test_api_notifications_endpoint PASSED            [100%]

============================= 15 passed in 8.17s ==============================
```

### Frontend Build Output:
```
> vite build
vite v5.4.21 building for production...
transforming...
✓ 1576 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.90 kB │ gzip:  0.50 kB
dist/assets/index-Yn8kHzgf.css    6.35 kB │ gzip:  1.93 kB
dist/assets/index-CriAb_eg.js   177.02 kB │ gzip: 54.17 kB
✓ built in 4.88s
```
