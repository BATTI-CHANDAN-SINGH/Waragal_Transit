from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models import Bus
from backend.app.occupancy_service import OccupancyService
from backend.app.simulator import TransitSimulator
from backend.app.schemas import (
    BusBasic, OccupancyEventCreate, OccupancyEventResponse,
    SimulationRequest, SimulationResponse
)

router = APIRouter(prefix="/api/buses", tags=["Dynamic Bus Occupancy"])

@router.get("", response_model=List[BusBasic])
def list_buses(db: Session = Depends(get_db)):
    """Retrieve all tracked transit buses with their current occupancy and vacant seats."""
    buses = db.query(Bus).all()
    results = []
    for b in buses:
        avail = max(0, b.capacity - b.current_occupancy)
        last_stop_name = b.last_stop.stop_name if b.last_stop else None
        results.append(
            BusBasic(
                bus_id=b.bus_id,
                route_id=b.route_id,
                capacity=b.capacity,
                current_occupancy=b.current_occupancy,
                available_seats=avail,
                last_stop_id=b.last_stop_id,
                last_stop_name=last_stop_name,
                last_updated=b.last_updated,
                status=b.status,
                crowding_level=b.crowding_level,
                data_provenance="SIMULATION_CALIBRATED"
            )
        )
    return results

@router.get("/{bus_id}/occupancy", response_model=BusBasic)
def get_bus_occupancy(bus_id: str, db: Session = Depends(get_db)):
    """Retrieve verified occupancy status and available seats for a specific bus."""
    service = OccupancyService(db)
    try:
        summary = service.get_bus_occupancy_summary(bus_id)
        return BusBasic(**summary)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{bus_id}/events", response_model=OccupancyEventResponse)
def submit_occupancy_event(
    bus_id: str,
    event_data: OccupancyEventCreate,
    db: Session = Depends(get_db)
):
    """
    Submit a boarding/alighting passenger count transition.
    Formula:
        Current Occupancy = Previous Occupancy + Boarded - Alighted
        Available Seats = Bus Capacity - Current Occupancy
    Validates non-negative counts, impossible alighting, and idempotency.
    """
    service = OccupancyService(db)
    try:
        event = service.process_occupancy_event(
            bus_id=bus_id,
            boarded=event_data.boarded,
            alighted=event_data.alighted,
            stop_id=event_data.stop_id,
            event_id=event_data.event_id,
            is_simulated=event_data.is_simulated
        )
        return OccupancyEventResponse(
            event_id=event.event_id,
            bus_id=event.bus_id,
            stop_id=event.stop_id,
            boarded=event.boarded,
            alighted=event.alighted,
            occupancy_before=event.occupancy_before,
            occupancy_after=event.occupancy_after,
            available_seats=event.available_seats,
            net_change=event.net_change,
            crowding_level=event.bus.crowding_level,
            timestamp=event.timestamp,
            is_simulated=event.is_simulated,
            data_provenance=event.data_provenance
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{bus_id}/simulate", response_model=SimulationResponse)
def simulate_passenger_events(
    bus_id: str,
    sim_data: SimulationRequest,
    db: Session = Depends(get_db)
):
    """
    Advance the bus through upcoming stops using simulated ticket machine transactions.
    Employs Gaussian/Poisson commuter distributions for Warangal stops.
    """
    simulator = TransitSimulator(db)
    try:
        res = simulator.advance_bus_simulation(
            bus_id=bus_id,
            steps=sim_data.steps,
            peak_hour=sim_data.peak_hour
        )
        return SimulationResponse(
            bus_id=res["bus_id"],
            simulation_steps=res["simulation_steps"],
            events=res["events"],
            final_occupancy=res["final_occupancy"],
            final_available_seats=res["final_available_seats"],
            final_crowding_level=res["final_crowding_level"],
            data_provenance="SIMULATED_TICKET_MACHINE"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
