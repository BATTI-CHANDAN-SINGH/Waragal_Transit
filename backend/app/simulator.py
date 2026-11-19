import random
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models import Bus, Route, Stop, StopTime, Trip, OccupancyEvent
from backend.app.occupancy_service import OccupancyService

# Stop demand weights calibrated for Warangal Tri-City landmarks
STOP_DEMAND_PROFILES = {
    "WGL_KZP_RLY": {"board_weight": 14, "alight_weight": 2},   # Rail terminus: heavy boarding
    "WGL_NIT_MAIN": {"board_weight": 9, "alight_weight": 8},     # University campus: high turnover
    "WGL_SUBEDARI": {"board_weight": 7, "alight_weight": 6},     # Courts & commercial
    "WGL_HNK_BS": {"board_weight": 16, "alight_weight": 12},    # Central bus terminus: major interchange
    "WGL_BHADRAKALI": {"board_weight": 4, "alight_weight": 5},  # Tourist & temple
    "WGL_MULUGU_X": {"board_weight": 6, "alight_weight": 5},    # Junction
    "WGL_KU_GATE": {"board_weight": 8, "alight_weight": 9},     # Student campus
    "WGL_MGM_HOSP": {"board_weight": 6, "alight_weight": 8},    # Hospital corridor
    "WGL_STN_MAIN": {"board_weight": 5, "alight_weight": 15},   # Rail station terminal: heavy exit
    "WGL_FORT": {"board_weight": 2, "alight_weight": 12}        # Historical terminus
}

class TransitSimulator:
    def __init__(self, db: Session):
        self.db = db
        self.occ_service = OccupancyService(db)

    def get_route_ordered_stops(self, route_id: str) -> List[str]:
        """Fetch the ordered sequence of stop IDs for a given route using scheduled trip stop sequences."""
        trip = self.db.query(Trip).filter(Trip.route_id == route_id).first()
        if not trip:
            return []

        stop_times = (
            self.db.query(StopTime)
            .filter(StopTime.trip_id == trip.trip_id)
            .order_by(StopTime.stop_sequence.asc())
            .all()
        )
        return [st.stop_id for st in stop_times]

    def advance_bus_simulation(
        self,
        bus_id: str,
        steps: int = 1,
        peak_hour: bool = False,
        random_seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Advance bus through upcoming stops on its route, simulating realistic ticket-machine events.
        """
        if random_seed is not None:
            random.seed(random_seed)

        bus = self.occ_service.get_bus_or_raise(bus_id)
        if not bus.route_id:
            raise ValueError(f"Bus {bus_id} is not currently assigned to a route.")

        ordered_stops = self.get_route_ordered_stops(bus.route_id)
        if not ordered_stops:
            raise ValueError(f"No stop sequence found for route {bus.route_id}.")

        # Find current index in stop sequence
        try:
            curr_idx = ordered_stops.index(bus.last_stop_id) if bus.last_stop_id in ordered_stops else 0
        except ValueError:
            curr_idx = 0

        multiplier = 1.6 if peak_hour else 1.0
        generated_events = []

        for step in range(steps):
            # Advance to next stop (looping around when route terminates)
            next_idx = (curr_idx + 1) % len(ordered_stops)
            stop_id = ordered_stops[next_idx]
            curr_idx = next_idx

            profile = STOP_DEMAND_PROFILES.get(stop_id, {"board_weight": 6, "alight_weight": 6})

            # Gaussian/Poisson-like simulated distribution
            base_board = max(0, int(random.gauss(profile["board_weight"] * multiplier, 3)))
            base_alight = max(0, int(random.gauss(profile["alight_weight"] * multiplier, 2)))

            # Alighting cannot exceed current occupancy
            alight = min(bus.current_occupancy, base_alight)

            # Boarding is capped by maximum physical bus space
            remaining_physical_space = max(0, int(bus.capacity * 1.3) - (bus.current_occupancy - alight))
            board = min(remaining_physical_space, base_board)

            # Record event via official occupancy ledger
            event = self.occ_service.process_occupancy_event(
                bus_id=bus.bus_id,
                boarded=board,
                alighted=alight,
                stop_id=stop_id,
                is_simulated=True,
                data_provenance="SIMULATED_TICKET_MACHINE"
            )

            generated_events.append({
                "step": step + 1,
                "event_id": event.event_id,
                "bus_id": bus.bus_id,
                "stop_id": stop_id,
                "stop_name": event.stop.stop_name if event.stop else stop_id,
                "boarded": board,
                "alighted": alight,
                "net_change": event.net_change,
                "occupancy_before": event.occupancy_before,
                "occupancy_after": event.occupancy_after,
                "available_seats": event.available_seats,
                "crowding_level": bus.crowding_level,
                "timestamp": event.timestamp,
                "is_simulated": True,
                "data_provenance": "SIMULATED_TICKET_MACHINE"
            })

        summary = self.occ_service.get_bus_occupancy_summary(bus_id)
        return {
            "bus_id": bus_id,
            "route_id": bus.route_id,
            "simulation_steps": steps,
            "events": generated_events,
            "final_occupancy": summary["current_occupancy"],
            "final_available_seats": summary["available_seats"],
            "final_crowding_level": summary["crowding_level"],
            "data_provenance": "SIMULATED_TICKET_MACHINE"
        }
