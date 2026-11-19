from datetime import datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field, ConfigDict

# ------------------------------------------------------------------
# Common & Health Schemas
# ------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    target_location: str
    target_region: str
    total_routes: int
    total_stops: int
    total_buses: int
    data_sources: List[str]
    timestamp: datetime

# ------------------------------------------------------------------
# Route & Stop Schemas
# ------------------------------------------------------------------
class StopBasic(BaseModel):
    stop_id: str
    stop_name: str
    stop_desc: Optional[str] = None
    stop_lat: float
    stop_lon: float
    zone_id: Optional[str] = None
    region: str
    is_sample: bool
    data_provenance: str

    model_config = ConfigDict(from_attributes=True)

class RouteBasic(BaseModel):
    route_id: str
    route_short_name: str
    route_long_name: Optional[str] = None
    agency_id: str
    route_type: int
    region: str
    is_sample: bool
    data_provenance: str

    model_config = ConfigDict(from_attributes=True)

class RouteDetail(RouteBasic):
    stops: List[StopBasic] = []
    active_buses: List[str] = []

class StopScheduleItem(BaseModel):
    trip_id: str
    route_id: str
    route_short_name: str
    arrival_time: str
    departure_time: str
    stop_sequence: int
    headsign: Optional[str] = None

# ------------------------------------------------------------------
# Bus & Occupancy Schemas
# ------------------------------------------------------------------
class BusBasic(BaseModel):
    bus_id: str
    route_id: str
    capacity: int
    current_occupancy: int
    available_seats: int
    last_stop_id: Optional[str] = None
    last_stop_name: Optional[str] = None
    last_updated: datetime
    status: str
    crowding_level: str
    data_provenance: str = "SIMULATION_CALIBRATED"

    model_config = ConfigDict(from_attributes=True)

class OccupancyEventCreate(BaseModel):
    boarded: int = Field(ge=0, description="Count of passengers boarding the bus")
    alighted: int = Field(ge=0, description="Count of passengers alighting the bus")
    stop_id: Optional[str] = Field(None, description="Stop ID where event occurred")
    event_id: Optional[str] = Field(None, description="Optional client-provided idempotency ID")
    is_simulated: bool = Field(True, description="Flag indicating simulated or real event")

class OccupancyEventResponse(BaseModel):
    event_id: str
    bus_id: str
    stop_id: Optional[str] = None
    boarded: int
    alighted: int
    occupancy_before: int
    occupancy_after: int
    available_seats: int
    net_change: int
    crowding_level: str
    timestamp: datetime
    is_simulated: bool
    data_provenance: str

class SimulationRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=10, description="Number of simulation steps to run")
    peak_hour: bool = Field(default=False, description="Whether to simulate peak-hour boarding rates")

class SimulationResponse(BaseModel):
    bus_id: str
    simulation_steps: int
    events: List[OccupancyEventResponse]
    final_occupancy: int
    final_available_seats: int
    final_crowding_level: str
    data_provenance: str = "SIMULATED_TICKET_MACHINE"

# ------------------------------------------------------------------
# Machine Learning Prediction Schemas
# ------------------------------------------------------------------
class PredictionResponse(BaseModel):
    bus_id: str
    current_occupancy: int
    bus_capacity: int
    current_available_seats: int
    target_stop_id: str
    target_stop_name: Optional[str] = None
    predicted_occupancy: int
    predicted_available_seats: int
    predicted_crowding_level: str
    confidence_score: float
    model_name: str
    baseline_occupancy: int
    features_used: Dict[str, Any]
    data_provenance: str = "ML_SIMULATION_CALIBRATED"

# ------------------------------------------------------------------
# NLP & RAG Schemas
# ------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Passenger natural language query")
    conversation_id: Optional[str] = None

class GroundedEntity(BaseModel):
    type: str
    value: str
    matched_id: Optional[str] = None

class ChatResponse(BaseModel):
    query: str
    intent: str
    entities: Dict[str, Any]
    answer: str
    grounded_records: List[Dict[str, Any]] = []
    source_attribution: str = "OFFICIAL_GTFS_PLUS_SIMULATED_LEDGER"
    llm_assisted: bool = False
    timestamp: datetime

# ------------------------------------------------------------------
# Notifications Schemas
# ------------------------------------------------------------------
class NotificationResponse(BaseModel):
    notification_id: str
    bus_id: Optional[str] = None
    stop_id: Optional[str] = None
    title: str
    message: str
    alert_type: str
    severity: str
    created_at: datetime
    is_read: bool

    model_config = ConfigDict(from_attributes=True)
