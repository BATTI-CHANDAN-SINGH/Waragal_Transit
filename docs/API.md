# AI Transportation System — REST API Reference

Base URL: `http://localhost:8000`  
Interactive Swagger Docs: `http://localhost:8000/docs`  
Interactive ReDoc: `http://localhost:8000/redoc`

---

## 1. System Health

### `GET /api/health`
Returns system status, active location, and dataset inventory.

**Sample Response:**
```json
{
  "status": "healthy",
  "target_location": "Warangal, Telangana, India",
  "target_region": "WARANGAL",
  "total_routes": 1505,
  "total_stops": 4719,
  "total_buses": 6,
  "data_sources": [
    "Curated Warangal Tri-City Transit Corridor (TS03 Fleet)",
    "Official TGSRTC GTFS Feed"
  ],
  "timestamp": "2026-11-19T02:30:41.661737Z"
}
```

---

## 2. Transit Directory

### `GET /api/routes`
Search and filter transit routes.

**Query Parameters:**
- `region` (optional): e.g. `WARANGAL`, `TGSRTC_STATEWIDE`
- `search` (optional): string match on route ID, number, or name
- `limit` (optional, default 50): max items to return

**Sample Response:**
```json
[
  {
    "route_id": "WGL-101",
    "route_short_name": "101",
    "route_long_name": "Kazipet Junction to Warangal Station via Hanamkonda (Tri-City Express)",
    "agency_id": "TGSRTC_WARANGAL",
    "route_type": 3,
    "region": "WARANGAL",
    "is_sample": true,
    "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
  }
]
```

### `GET /api/routes/{route_id}`
Retrieve complete route details including ordered stop sequence and active buses.

### `GET /api/stops`
Search and list transit stops.

**Query Parameters:**
- `region` (optional): `WARANGAL` or statewide
- `search` (optional): search term (e.g. `NIT`, `Kazipet`)
- `limit` (optional, default 50)

### `GET /api/schedules`
Retrieve scheduled timetable departures for a route or stop.

---

## 3. Dynamic Bus Occupancy & Simulation

### `GET /api/buses`
List all tracked transit buses with current occupancy and available seat counts.

**Sample Response:**
```json
[
  {
    "bus_id": "TS03-Z-101",
    "route_id": "WGL-101",
    "capacity": 50,
    "current_occupancy": 21,
    "available_seats": 29,
    "last_stop_id": "WGL_KZP_RLY",
    "last_stop_name": "Kazipet Railway Junction",
    "last_updated": "2026-11-19T02:30:00Z",
    "status": "ACTIVE",
    "crowding_level": "LOW",
    "data_provenance": "SIMULATION_CALIBRATED"
  }
]
```

### `GET /api/buses/{bus_id}/occupancy`
Get verified real-time occupancy status for a specific bus.

### `POST /api/buses/{bus_id}/events`
Submit a passenger boarding/alighting transition. Validates non-negative counts, impossible transitions, and idempotency.

**Request Body:**
```json
{
  "boarded": 5,
  "alighted": 2,
  "stop_id": "WGL_NIT_MAIN",
  "event_id": "optional-uuid-for-idempotency",
  "is_simulated": true
}
```

### `POST /api/buses/{bus_id}/simulate`
Advance the bus through upcoming stops using ticket-machine simulation.

**Request Body:**
```json
{
  "steps": 2,
  "peak_hour": false
}
```

---

## 4. Machine Learning Occupancy Prediction

### `GET /api/buses/{bus_id}/prediction`
Predict occupancy and seat availability at an upcoming stop ahead of time.

**Query Parameters:**
- `target_stop_id` (required): Stop ID where the passenger intends to board (e.g. `WGL_HNK_BS`)
- `target_time` (optional): `HH:MM` expected arrival time

**Sample Response:**
```json
{
  "bus_id": "TS03-Z-101",
  "current_occupancy": 25,
  "bus_capacity": 50,
  "current_available_seats": 25,
  "target_stop_id": "WGL_HNK_BS",
  "target_stop_name": "Hanamkonda Bus Station (HBS)",
  "predicted_occupancy": 40,
  "predicted_available_seats": 10,
  "predicted_crowding_level": "HIGH",
  "confidence_score": 0.88,
  "model_name": "RandomForestRegressor (100 Trees with Stop Sequence & Peak-Hour Features)",
  "baseline_occupancy": 25,
  "features_used": {
    "prior_occupancy": 25,
    "bus_capacity": 50,
    "stop_sequence_delta": 3,
    "target_stop_encoded": 3,
    "hour_of_day": 8,
    "is_peak_hour": 1,
    "day_of_week": 3,
    "is_weekend": 0
  },
  "data_provenance": "ML_SIMULATION_CALIBRATED"
}
```

---

## 5. NLP Assistant & Grounded RAG

### `POST /api/chat`
Natural Language Processing query endpoint with grounded database retrieval.

**Request Body:**
```json
{
  "message": "Will I get a seat on bus TS03-Z-101 at Hanamkonda Bus Station?"
}
```

**Sample Response:**
```json
{
  "query": "Will I get a seat on bus TS03-Z-101 at Hanamkonda Bus Station?",
  "intent": "seat_availability",
  "entities": {
    "bus_id": "TS03-Z-101",
    "route_id": null,
    "stop_id": "WGL_HNK_BS",
    "stop_name": "Hanamkonda Bus Station (HBS)",
    "time_expression": null
  },
  "answer": "**Seat Availability at Hanamkonda Bus Station (HBS):**\n\n- **Approaching Bus:** TS03-Z-101 (Route WGL-101)\n- **Current State:** 25/50 passengers onboard (25 seats currently open).\n- **Predicted Status at Hanamkonda Bus Station (HBS):** 40/50 passengers (10 estimated seats, HIGH crowding).\n\n**Verdict:** Moderate chance of a seat (~10 seats forecasted). Arrive slightly early at the stop.\n\n*Note: Forecast generated via Random Forest ML model (confidence score: 88%).*",
  "grounded_records": [
    {
      "bus_id": "TS03-Z-101",
      "pred_occupancy": 40,
      "pred_seats": 10,
      "model": "RandomForestRegressor"
    }
  ],
  "source_attribution": "ML_SIMULATION_CALIBRATED",
  "llm_assisted": false,
  "timestamp": "2026-11-19T02:30:00Z"
}
```

---

## 6. Notifications

### `GET /api/notifications`
Retrieve passenger crowding alerts and low-seat warnings.

### `POST /api/notifications/{notification_id}/read`
Mark a notification as read.
