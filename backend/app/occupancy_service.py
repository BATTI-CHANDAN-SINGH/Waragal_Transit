import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from backend.app.models import Bus, OccupancyEvent, Stop, Route, Notification, OccupancySnapshot

def utc_now():
    return datetime.now(timezone.utc)

def calculate_crowding_level(occupancy: int, capacity: int) -> str:
    """
    Determine passenger crowding level:
    - LOW: < 45% of seated capacity
    - MODERATE: 45% to < 75%
    - HIGH: 75% to < 95%
    - FULL: >= 95%
    """
    if capacity <= 0:
        return "FULL"
    ratio = occupancy / capacity
    if ratio >= 0.95:
        return "FULL"
    elif ratio >= 0.75:
        return "HIGH"
    elif ratio >= 0.45:
        return "MODERATE"
    return "LOW"


class OccupancyService:
    def __init__(self, db: Session):
        self.db = db

    def get_bus_or_raise(self, bus_id: str) -> Bus:
        bus = self.db.query(Bus).filter(Bus.bus_id == bus_id).first()
        if not bus:
            raise ValueError(f"Bus '{bus_id}' was not found in the transit registry.")
        return bus

    def get_bus_occupancy_summary(self, bus_id: str) -> Dict[str, Any]:
        """Retrieve real-time occupancy and capacity breakdown for a given bus."""
        bus = self.get_bus_or_raise(bus_id)
        route_name = bus.route.route_short_name if bus.route else None
        last_stop_name = bus.last_stop.stop_name if bus.last_stop else None
        available_seats = max(0, bus.capacity - bus.current_occupancy)
        crowd = calculate_crowding_level(bus.current_occupancy, bus.capacity)

        return {
            "bus_id": bus.bus_id,
            "route_id": bus.route_id,
            "route_short_name": route_name,
            "capacity": bus.capacity,
            "current_occupancy": bus.current_occupancy,
            "available_seats": available_seats,
            "crowding_level": crowd,
            "last_stop_id": bus.last_stop_id,
            "last_stop_name": last_stop_name,
            "last_updated": bus.last_updated,
            "status": bus.status,
            "data_provenance": "SIMULATION_CALIBRATED"
        }

    def process_occupancy_event(
        self,
        bus_id: str,
        boarded: int,
        alighted: int,
        stop_id: Optional[str] = None,
        event_id: Optional[str] = None,
        is_simulated: bool = True,
        data_provenance: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> OccupancyEvent:
        """
        Record a validated boarding/alighting transition in the event ledger.
        Core Rule:
            occupancy_after = max(0, occupancy_before + boarded - alighted)
            available_seats = max(0, capacity - occupancy_after)
        """
        # 1. Validation of non-negative inputs
        if boarded < 0:
            raise ValueError(f"Invalid boarded count: {boarded}. Must be non-negative (>= 0).")
        if alighted < 0:
            raise ValueError(f"Invalid alighted count: {alighted}. Must be non-negative (>= 0).")

        bus = self.get_bus_or_raise(bus_id)

        # 2. Prevent impossible transitions: cannot alight more passengers than currently onboard
        if alighted > bus.current_occupancy:
            raise ValueError(
                f"Impossible transition: attempted to alight {alighted} passengers, but only "
                f"{bus.current_occupancy} passengers are currently onboard bus {bus_id}."
            )

        # 3. Duplicate event check (idempotency)
        evt_uuid = event_id or f"EVT_{bus_id}_{uuid.uuid4().hex[:12]}"
        existing_event = self.db.query(OccupancyEvent).filter(OccupancyEvent.event_id == evt_uuid).first()
        if existing_event:
            raise ValueError(f"Duplicate event detected: event_id '{evt_uuid}' has already been processed.")

        # 4. Calculate transitions
        occ_before = bus.current_occupancy
        net_change = boarded - alighted
        occ_after = max(0, occ_before + net_change)

        # Indian transit buses allow standing passengers up to ~1.3x seated capacity
        max_physical_limit = int(bus.capacity * 1.3)
        if occ_after > max_physical_limit:
            occ_after = max_physical_limit

        avail_seats = max(0, bus.capacity - occ_after)
        crowd = calculate_crowding_level(occ_after, bus.capacity)
        event_ts = timestamp or utc_now()
        provenance = data_provenance or ("SIMULATED_TICKET_MACHINE" if is_simulated else "REAL_OBSERVATION")

        # 5. Create event in ledger
        event = OccupancyEvent(
            event_id=evt_uuid,
            bus_id=bus_id,
            stop_id=stop_id or bus.last_stop_id,
            boarded=boarded,
            alighted=alighted,
            occupancy_before=occ_before,
            occupancy_after=occ_after,
            available_seats=avail_seats,
            net_change=net_change,
            timestamp=event_ts,
            is_simulated=is_simulated,
            data_provenance=provenance
        )
        self.db.add(event)

        # 6. Update bus state
        bus.current_occupancy = occ_after
        bus.crowding_level = crowd
        if stop_id:
            bus.last_stop_id = stop_id
        bus.last_updated = event_ts

        # 7. Record snapshot
        snapshot = OccupancySnapshot(
            snapshot_id=f"SNAP_{uuid.uuid4().hex[:10]}",
            bus_id=bus_id,
            stop_id=stop_id or bus.last_stop_id,
            occupancy=occ_after,
            capacity=bus.capacity,
            available_seats=avail_seats,
            crowding_level=crowd,
            timestamp=event_ts
        )
        self.db.add(snapshot)

        # 8. Trigger notifications on crowding or low seat availability
        if avail_seats <= 5 and max(0, bus.capacity - occ_before) > 5:
            notif = Notification(
                notification_id=f"NOTIF_SEATS_{uuid.uuid4().hex[:10]}",
                bus_id=bus_id,
                stop_id=stop_id,
                title=f"Low Seat Availability: Bus {bus_id}",
                message=f"Bus {bus_id} on route {bus.route_id} has only {avail_seats} seats remaining.",
                alert_type="LOW_SEATS",
                severity="WARNING",
                created_at=event_ts,
                is_read=False
            )
            self.db.add(notif)
        elif crowd in ["HIGH", "FULL"] and occ_before < int(bus.capacity * 0.75):
            notif = Notification(
                notification_id=f"NOTIF_CROWD_{uuid.uuid4().hex[:10]}",
                bus_id=bus_id,
                stop_id=stop_id,
                title=f"High Crowding Alert: Bus {bus_id}",
                message=f"Bus {bus_id} reached {crowd} capacity ({occ_after}/{bus.capacity} onboard).",
                alert_type="HIGH_CROWDING",
                severity="ALERT" if crowd == "FULL" else "WARNING",
                created_at=event_ts,
                is_read=False
            )
            self.db.add(notif)

        self.db.commit()
        self.db.refresh(event)
        return event
