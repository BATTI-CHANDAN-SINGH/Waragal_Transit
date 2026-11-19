import uuid
import pytest
from backend.app.database import SessionLocal
from backend.app.models import Bus, Route, Stop, OccupancyEvent, Notification
from backend.app.occupancy_service import OccupancyService, calculate_crowding_level
from backend.app.ml_predictor import ml_predictor
from backend.app.nlp_assistant import NLPAssistant
from backend.app.routers.health import get_health
from backend.app.routers.transit import get_routes, get_stops, get_route_detail, get_schedules
from backend.app.routers.occupancy import list_buses, get_bus_occupancy, submit_occupancy_event, simulate_passenger_events
from backend.app.routers.prediction import get_bus_prediction
from backend.app.routers.chat import handle_chat_query
from backend.app.routers.notifications import get_notifications
from backend.app.schemas import (
    OccupancyEventCreate, SimulationRequest, ChatRequest,
    HealthResponse, RouteBasic, StopBasic, BusBasic, PredictionResponse, ChatResponse
)

# -------------------------------------------------------------
# 1. Database & Seeding Tests
# -------------------------------------------------------------
def test_database_and_stops_seeded():
    db = SessionLocal()
    try:
        warangal_stops = db.query(Stop).filter(Stop.region == "WARANGAL").all()
        assert len(warangal_stops) >= 10, "Warangal corridor stops should be seeded"

        kzp = db.query(Stop).filter(Stop.stop_id == "WGL_KZP_RLY").first()
        assert kzp is not None
        assert "Kazipet" in kzp.stop_name
        assert kzp.data_provenance == "WARANGAL_REGIONAL_SAMPLE"

        buses = db.query(Bus).all()
        assert len(buses) >= 6, "At least 6 active buses should exist"

        tgsrtc_routes = db.query(Route).filter(Route.data_provenance == "OFFICIAL_GTFS").all()
        assert len(tgsrtc_routes) > 0, "Official GTFS routes should be present in database"
    finally:
        db.close()

# -------------------------------------------------------------
# 2. Occupancy Calculation & Validation Tests
# -------------------------------------------------------------
def test_occupancy_formula_and_ledger():
    db = SessionLocal()
    try:
        service = OccupancyService(db)
        bus = service.get_bus_or_raise("TS03-Z-101")
        initial_occ = bus.current_occupancy

        # Board 5 passengers
        evt1 = service.process_occupancy_event(
            bus_id="TS03-Z-101",
            boarded=5,
            alighted=0,
            stop_id="WGL_NIT_MAIN"
        )
        assert evt1.occupancy_after == initial_occ + 5
        assert evt1.net_change == 5
        assert evt1.available_seats == max(0, bus.capacity - (initial_occ + 5))

        # Alight 3 passengers
        evt2 = service.process_occupancy_event(
            bus_id="TS03-Z-101",
            boarded=0,
            alighted=3,
            stop_id="WGL_SUBEDARI"
        )
        assert evt2.occupancy_after == initial_occ + 5 - 3
        assert evt2.net_change == -3
    finally:
        db.close()

def test_occupancy_validation_negative_counts():
    db = SessionLocal()
    try:
        service = OccupancyService(db)
        with pytest.raises(ValueError, match="non-negative"):
            service.process_occupancy_event(
                bus_id="TS03-Z-101",
                boarded=-5,
                alighted=0
            )

        with pytest.raises(ValueError, match="non-negative"):
            service.process_occupancy_event(
                bus_id="TS03-Z-101",
                boarded=2,
                alighted=-1
            )
    finally:
        db.close()

def test_occupancy_validation_impossible_alighting():
    db = SessionLocal()
    try:
        service = OccupancyService(db)
        bus = service.get_bus_or_raise("TS03-Z-101")
        impossible_count = bus.current_occupancy + 100

        with pytest.raises(ValueError, match="Impossible transition"):
            service.process_occupancy_event(
                bus_id="TS03-Z-101",
                boarded=0,
                alighted=impossible_count
            )
    finally:
        db.close()

def test_occupancy_duplicate_event_rejection():
    db = SessionLocal()
    try:
        service = OccupancyService(db)
        unique_evt_id = f"TEST_DUP_{uuid.uuid4().hex}"

        # First execution succeeds
        service.process_occupancy_event(
            bus_id="TS03-Z-101",
            boarded=1,
            alighted=0,
            event_id=unique_evt_id
        )

        # Second duplicate execution must be rejected
        with pytest.raises(ValueError, match="Duplicate event detected"):
            service.process_occupancy_event(
                bus_id="TS03-Z-101",
                boarded=1,
                alighted=0,
                event_id=unique_evt_id
            )
    finally:
        db.close()

# -------------------------------------------------------------
# 3. Machine Learning Predictor Tests
# -------------------------------------------------------------
def test_ml_predictor_inference():
    res = ml_predictor.predict_occupancy(
        prior_occupancy=25,
        bus_capacity=50,
        current_stop_id="WGL_KZP_RLY",
        target_stop_id="WGL_HNK_BS",
        route_stops=["WGL_KZP_RLY", "WGL_NIT_MAIN", "WGL_SUBEDARI", "WGL_HNK_BS"]
    )
    assert "predicted_occupancy" in res
    assert "predicted_available_seats" in res
    assert 0 <= res["predicted_occupancy"] <= int(50 * 1.3)
    assert res["predicted_available_seats"] == max(0, 50 - res["predicted_occupancy"])
    assert res["confidence_score"] >= 0.50
    assert res["baseline_occupancy"] == 25

def test_ml_metrics_comparison():
    assert ml_predictor.metrics is not None
    m = ml_predictor.metrics
    assert "model_mae" in m
    assert "baseline_mae" in m
    assert m["model_mae"] < m["baseline_mae"], "Trained model should outperform baseline MAE"
    assert m["model_rmse"] < m["baseline_rmse"], "Trained model should outperform baseline RMSE"

# -------------------------------------------------------------
# 4. NLP Assistant & RAG Tests
# -------------------------------------------------------------
def test_nlp_intent_and_entity_extraction():
    db = SessionLocal()
    try:
        assistant = NLPAssistant(db)

        # Test intent detection
        assert assistant.extract_intent("Will I get a seat on bus TS03-Z-101?") == "seat_availability"
        assert assistant.extract_intent("How crowded is the bus right now?") == "current_occupancy"
        assert assistant.extract_intent("What is the schedule for route 101?") == "schedule_lookup"
        assert assistant.extract_intent("Which bus should I consider instead?") == "alternative_bus"

        # Test entity detection
        ents = assistant.extract_entities("Will I get a seat at NIT Warangal on bus 101?")
        assert ents["stop_id"] == "WGL_NIT_MAIN"
        assert ents["bus_id"] == "TS03-Z-101"
    finally:
        db.close()

def test_nlp_grounded_answer_synthesis():
    db = SessionLocal()
    try:
        assistant = NLPAssistant(db)
        res = assistant.answer_query("Will I get a seat on bus TS03-Z-101 at Hanamkonda?")
        assert res["intent"] == "seat_availability"
        assert "Seat Availability" in res["answer"]
        assert len(res["grounded_records"]) > 0
    finally:
        db.close()

# -------------------------------------------------------------
# 5. REST API Router Tests
# -------------------------------------------------------------
def test_api_health_endpoint():
    db = SessionLocal()
    try:
        data = get_health(db=db)
        assert data.status == "healthy"
        assert data.target_location == "Warangal, Telangana, India"
        assert data.total_routes > 0
        assert data.total_stops > 0
        assert data.total_buses >= 6
    finally:
        db.close()

def test_api_routes_and_stops():
    db = SessionLocal()
    try:
        routes = get_routes(region="WARANGAL", search=None, limit=10, db=db)
        assert len(routes) >= 4
        assert any(r.route_short_name == "101" for r in routes)

        stops = get_stops(region="WARANGAL", search="NIT", limit=5, db=db)
        assert len(stops) >= 1
        assert "NIT" in stops[0].stop_name

        detail = get_route_detail(route_id="WGL-101", db=db)
        assert len(detail.stops) >= 5
        assert len(detail.active_buses) >= 1
    finally:
        db.close()

def test_api_bus_occupancy_and_prediction():
    db = SessionLocal()
    try:
        buses = list_buses(db=db)
        assert len(buses) >= 6

        occ = get_bus_occupancy("TS03-Z-101", db=db)
        assert occ.bus_id == "TS03-Z-101"
        assert hasattr(occ, "available_seats")
        assert hasattr(occ, "crowding_level")

        pred = get_bus_prediction(bus_id="TS03-Z-101", target_stop_id="WGL_HNK_BS", target_time=None, db=db)
        assert pred.target_stop_id == "WGL_HNK_BS"
        assert hasattr(pred, "predicted_occupancy")
        assert hasattr(pred, "confidence_score")
        assert pred.predicted_available_seats == max(0, pred.bus_capacity - pred.predicted_occupancy)
    finally:
        db.close()

def test_api_chat_endpoint():
    db = SessionLocal()
    try:
        req = ChatRequest(message="What is the schedule for route WGL-101?")
        chat_data = handle_chat_query(request=req, db=db)
        assert chat_data.intent == "schedule_lookup"
        assert "Schedule" in chat_data.answer
    finally:
        db.close()

def test_api_simulation_endpoint():
    db = SessionLocal()
    try:
        req = SimulationRequest(steps=2, peak_hour=False)
        sim_data = simulate_passenger_events(bus_id="TS03-Z-101", sim_data=req, db=db)
        assert sim_data.simulation_steps == 2
        assert len(sim_data.events) == 2
        assert sim_data.events[0].bus_id == "TS03-Z-101"
    finally:
        db.close()

def test_api_notifications_endpoint():
    db = SessionLocal()
    try:
        notifs = get_notifications(limit=10, unread_only=False, db=db)
        assert isinstance(notifs, list)
    finally:
        db.close()
