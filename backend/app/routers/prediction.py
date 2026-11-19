from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models import Bus, Stop, Trip, StopTime
from backend.app.ml_predictor import ml_predictor
from backend.app.schemas import PredictionResponse

router = APIRouter(prefix="/api/buses", tags=["ML Occupancy Prediction"])

@router.get("/{bus_id}/prediction", response_model=PredictionResponse)
def get_bus_prediction(
    bus_id: str,
    target_stop_id: str = Query(..., description="Target Stop ID to forecast occupancy for"),
    target_time: Optional[str] = Query(None, description="Optional target arrival time (HH:MM)"),
    db: Session = Depends(get_db)
):
    """
    Predict occupancy and available seats at an upcoming target stop.
    Uses trained Random Forest Regressor trained on peak-hour, sequence delta, and stop features.
    """
    bus = db.query(Bus).filter(Bus.bus_id == bus_id).first()
    if not bus:
        raise HTTPException(status_code=404, detail=f"Bus '{bus_id}' not found.")

    target_stop = db.query(Stop).filter(Stop.stop_id == target_stop_id).first()
    if not target_stop:
        raise HTTPException(status_code=404, detail=f"Target stop '{target_stop_id}' not found.")

    # Get ordered stops for bus route
    route_stops = []
    if bus.route_id:
        trip = db.query(Trip).filter(Trip.route_id == bus.route_id).first()
        if trip:
            sts = (
                db.query(StopTime)
                .filter(StopTime.trip_id == trip.trip_id)
                .order_by(StopTime.stop_sequence.asc())
                .all()
            )
            route_stops = [s.stop_id for s in sts]

    current_stop = bus.last_stop_id or (route_stops[0] if route_stops else target_stop_id)

    pred = ml_predictor.predict_occupancy(
        prior_occupancy=bus.current_occupancy,
        bus_capacity=bus.capacity,
        current_stop_id=current_stop,
        target_stop_id=target_stop_id,
        route_stops=route_stops,
        target_time_str=target_time
    )

    avail_current = max(0, bus.capacity - bus.current_occupancy)

    return PredictionResponse(
        bus_id=bus.bus_id,
        current_occupancy=bus.current_occupancy,
        bus_capacity=bus.capacity,
        current_available_seats=avail_current,
        target_stop_id=target_stop_id,
        target_stop_name=target_stop.stop_name,
        predicted_occupancy=pred["predicted_occupancy"],
        predicted_available_seats=pred["predicted_available_seats"],
        predicted_crowding_level=pred["predicted_crowding_level"],
        confidence_score=pred["confidence_score"],
        model_name=pred["model_name"],
        baseline_occupancy=pred["baseline_occupancy"],
        features_used=pred["features_used"],
        data_provenance=pred["data_provenance"]
    )
