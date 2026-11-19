from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.database import get_db
from backend.app.models import Route, Stop, Trip, StopTime, Bus
from backend.app.schemas import RouteBasic, RouteDetail, StopBasic, StopScheduleItem

router = APIRouter(prefix="/api", tags=["Transit Directory"])

@router.get("/routes", response_model=List[RouteBasic])
def get_routes(
    region: Optional[str] = Query(None, description="Filter by region (e.g. WARANGAL, TGSRTC_STATEWIDE)"),
    search: Optional[str] = Query(None, description="Search route name or number"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Retrieve transit routes."""
    query = db.query(Route)
    if region:
        query = query.filter(Route.region == region.upper())
    if search:
        s = f"%{search}%"
        query = query.filter(or_(Route.route_id.ilike(s), Route.route_short_name.ilike(s), Route.route_long_name.ilike(s)))

    # Order Warangal sample corridor routes first
    return query.order_by(Route.is_sample.desc(), Route.route_short_name.asc()).limit(limit).all()

@router.get("/routes/{route_id}", response_model=RouteDetail)
def get_route_detail(route_id: str, db: Session = Depends(get_db)):
    """Retrieve full details of a route, including its ordered sequence of stops and active fleet."""
    route = db.query(Route).filter(Route.route_id == route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail=f"Route '{route_id}' was not found.")

    trip = db.query(Trip).filter(Trip.route_id == route_id).first()
    stops = []
    if trip:
        st_rows = (
            db.query(Stop)
            .join(StopTime, Stop.stop_id == StopTime.stop_id)
            .filter(StopTime.trip_id == trip.trip_id)
            .order_by(StopTime.stop_sequence.asc())
            .all()
        )
        stops = st_rows

    active_buses = [b.bus_id for b in db.query(Bus).filter(Bus.route_id == route_id).all()]

    return RouteDetail(
        route_id=route.route_id,
        route_short_name=route.route_short_name,
        route_long_name=route.route_long_name,
        agency_id=route.agency_id,
        route_type=route.route_type,
        region=route.region,
        is_sample=route.is_sample,
        data_provenance=route.data_provenance,
        stops=stops,
        active_buses=active_buses
    )

@router.get("/stops", response_model=List[StopBasic])
def get_stops(
    region: Optional[str] = Query(None, description="Filter by region (e.g. WARANGAL, TGSRTC_STATEWIDE)"),
    search: Optional[str] = Query(None, description="Search stop name or ID"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Retrieve transit stops."""
    query = db.query(Stop)
    if region:
        query = query.filter(Stop.region == region.upper())
    if search:
        s = f"%{search}%"
        query = query.filter(or_(Stop.stop_id.ilike(s), Stop.stop_name.ilike(s)))

    return query.order_by(Stop.is_sample.desc(), Stop.stop_name.asc()).limit(limit).all()

@router.get("/schedules", response_model=List[StopScheduleItem])
def get_schedules(
    route_id: Optional[str] = Query(None, description="Route ID to retrieve scheduled departures"),
    stop_id: Optional[str] = Query(None, description="Stop ID to retrieve passing trips"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Retrieve official timetable schedules for a given route or stop."""
    if not route_id and not stop_id:
        raise HTTPException(status_code=400, detail="Provide at least one of route_id or stop_id.")

    query = (
        db.query(
            StopTime.trip_id,
            Trip.route_id,
            Route.route_short_name,
            StopTime.arrival_time,
            StopTime.departure_time,
            StopTime.stop_sequence,
            Trip.trip_short_name
        )
        .join(Trip, StopTime.trip_id == Trip.trip_id)
        .join(Route, Trip.route_id == Route.route_id)
    )

    if route_id:
        query = query.filter(Trip.route_id == route_id)
    if stop_id:
        query = query.filter(StopTime.stop_id == stop_id)

    rows = query.order_by(StopTime.departure_time.asc()).limit(limit).all()

    return [
        StopScheduleItem(
            trip_id=r[0],
            route_id=r[1],
            route_short_name=r[2],
            arrival_time=r[3],
            departure_time=r[4],
            stop_sequence=r[5],
            headsign=r[6]
        )
        for r in rows
    ]
