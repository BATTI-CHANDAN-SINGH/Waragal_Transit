import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Index, Text
)
from sqlalchemy.orm import relationship
from backend.app.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class Route(Base):
    __tablename__ = "routes"

    route_id = Column(String, primary_key=True, index=True)
    route_short_name = Column(String, index=True)
    route_long_name = Column(String, nullable=True)
    agency_id = Column(String, default="TGSRTC")
    route_type = Column(Integer, default=3)  # 3 = Bus
    region = Column(String, index=True, default="WARANGAL")
    is_sample = Column(Boolean, default=False)
    data_provenance = Column(String, default="OFFICIAL_GTFS")

    # Relationships
    trips = relationship("Trip", back_populates="route", cascade="all, delete-orphan")
    buses = relationship("Bus", back_populates="route")

    __table_args__ = (
        Index("idx_routes_region", "region"),
        Index("idx_routes_short_name", "route_short_name"),
    )


class Stop(Base):
    __tablename__ = "stops"

    stop_id = Column(String, primary_key=True, index=True)
    stop_name = Column(String, index=True, nullable=False)
    stop_desc = Column(Text, nullable=True)
    stop_lat = Column(Float, nullable=False)
    stop_lon = Column(Float, nullable=False)
    zone_id = Column(String, nullable=True)
    region = Column(String, index=True, default="WARANGAL")
    is_sample = Column(Boolean, default=False)
    data_provenance = Column(String, default="OFFICIAL_GTFS")

    # Relationships
    stop_times = relationship("StopTime", back_populates="stop")

    __table_args__ = (
        Index("idx_stops_region", "region"),
        Index("idx_stops_name", "stop_name"),
    )


class Trip(Base):
    __tablename__ = "trips"

    trip_id = Column(String, primary_key=True, index=True)
    route_id = Column(String, ForeignKey("routes.route_id"), index=True, nullable=False)
    service_id = Column(String, default="MTWTFSS")
    trip_headsign = Column(String, nullable=True)
    trip_short_name = Column(String, nullable=True)
    direction_id = Column(Integer, default=0)
    region = Column(String, index=True, default="WARANGAL")
    data_provenance = Column(String, default="OFFICIAL_GTFS")

    # Relationships
    route = relationship("Route", back_populates="trips")
    stop_times = relationship("StopTime", back_populates="trip", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_trips_route_id", "route_id"),
    )


class StopTime(Base):
    __tablename__ = "stop_times"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String, ForeignKey("trips.trip_id"), index=True, nullable=False)
    stop_id = Column(String, ForeignKey("stops.stop_id"), index=True, nullable=False)
    stop_sequence = Column(Integer, nullable=False)
    arrival_time = Column(String, nullable=False)  # HH:MM:SS
    departure_time = Column(String, nullable=False) # HH:MM:SS

    # Relationships
    trip = relationship("Trip", back_populates="stop_times")
    stop = relationship("Stop", back_populates="stop_times")

    __table_args__ = (
        Index("idx_st_trip_seq", "trip_id", "stop_sequence"),
        Index("idx_st_stop_id", "stop_id"),
    )


class Bus(Base):
    __tablename__ = "buses"

    bus_id = Column(String, primary_key=True, index=True)
    route_id = Column(String, ForeignKey("routes.route_id"), index=True, nullable=False)
    capacity = Column(Integer, default=50, nullable=False)
    current_occupancy = Column(Integer, default=0, nullable=False)
    last_stop_id = Column(String, ForeignKey("stops.stop_id"), nullable=True)
    last_updated = Column(DateTime, default=utc_now)
    status = Column(String, default="ACTIVE")  # ACTIVE, MAINTENANCE, OFF_DUTY
    crowding_level = Column(String, default="LOW") # LOW, MODERATE, CROWDED, FULL

    # Relationships
    route = relationship("Route", back_populates="buses")
    last_stop = relationship("Stop")
    events = relationship("OccupancyEvent", back_populates="bus", cascade="all, delete-orphan")
    snapshots = relationship("OccupancySnapshot", back_populates="bus", cascade="all, delete-orphan")


class OccupancyEvent(Base):
    __tablename__ = "occupancy_events"

    event_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    bus_id = Column(String, ForeignKey("buses.bus_id"), index=True, nullable=False)
    stop_id = Column(String, ForeignKey("stops.stop_id"), nullable=True)
    boarded = Column(Integer, default=0, nullable=False)
    alighted = Column(Integer, default=0, nullable=False)
    occupancy_before = Column(Integer, nullable=False)
    occupancy_after = Column(Integer, nullable=False)
    available_seats = Column(Integer, nullable=False)
    net_change = Column(Integer, nullable=False)
    timestamp = Column(DateTime, default=utc_now, index=True)
    is_simulated = Column(Boolean, default=True)
    data_provenance = Column(String, default="SIMULATED_TICKET_MACHINE")

    # Relationships
    bus = relationship("Bus", back_populates="events")
    stop = relationship("Stop")

    __table_args__ = (
        Index("idx_events_bus_time", "bus_id", "timestamp"),
    )


class OccupancySnapshot(Base):
    __tablename__ = "occupancy_snapshots"

    snapshot_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    bus_id = Column(String, ForeignKey("buses.bus_id"), index=True, nullable=False)
    stop_id = Column(String, ForeignKey("stops.stop_id"), nullable=True)
    occupancy = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    available_seats = Column(Integer, nullable=False)
    crowding_level = Column(String, nullable=False)
    timestamp = Column(DateTime, default=utc_now, index=True)

    # Relationships
    bus = relationship("Bus", back_populates="snapshots")


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    bus_id = Column(String, ForeignKey("buses.bus_id"), nullable=True, index=True)
    stop_id = Column(String, ForeignKey("stops.stop_id"), nullable=True)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    alert_type = Column(String, default="LOW_SEATS") # LOW_SEATS, HIGH_CROWDING, OCCUPANCY_CHANGE, SYSTEM_INFO
    severity = Column(String, default="INFO") # INFO, WARNING, ALERT
    created_at = Column(DateTime, default=utc_now, index=True)
    is_read = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_notif_created", "created_at"),
    )


class SystemMetadata(Base):
    __tablename__ = "system_metadata"

    key = Column(String, primary_key=True)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=utc_now)
