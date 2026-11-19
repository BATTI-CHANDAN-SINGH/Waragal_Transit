import os
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.config import settings
from backend.app.models import Route, Stop, Trip, StopTime, Bus
from backend.app.occupancy_service import OccupancyService, calculate_crowding_level
from backend.app.ml_predictor import ml_predictor

def utc_now():
    return datetime.now(timezone.utc)

# Known landmark dictionary for entity extraction in Warangal
LANDMARK_SYNONYMS = {
    "kazipet": "WGL_KZP_RLY",
    "kzp": "WGL_KZP_RLY",
    "railway junction": "WGL_KZP_RLY",
    "nit": "WGL_NIT_MAIN",
    "nit warangal": "WGL_NIT_MAIN",
    "rec": "WGL_NIT_MAIN",
    "subedari": "WGL_SUBEDARI",
    "collectorate": "WGL_SUBEDARI",
    "hanamkonda": "WGL_HNK_BS",
    "hanumakonda": "WGL_HNK_BS",
    "hbs": "WGL_HNK_BS",
    "bhadrakali": "WGL_BHADRAKALI",
    "mulugu": "WGL_MULUGU_X",
    "mulugu x road": "WGL_MULUGU_X",
    "ku": "WGL_KU_GATE",
    "kakatiya university": "WGL_KU_GATE",
    "mgm": "WGL_MGM_HOSP",
    "mgm hospital": "WGL_MGM_HOSP",
    "warangal station": "WGL_STN_MAIN",
    "warangal rly": "WGL_STN_MAIN",
    "fort warangal": "WGL_FORT",
    "qila": "WGL_FORT"
}

ROUTE_SYNONYMS = {
    "101": "WGL-101",
    "wgl 101": "WGL-101",
    "wgl-101": "WGL-101",
    "102": "WGL-102",
    "wgl 102": "WGL-102",
    "wgl-102": "WGL-102",
    "103": "WGL-103",
    "wgl 103": "WGL-103",
    "wgl-103": "WGL-103",
    "104": "WGL-104",
    "wgl 104": "WGL-104",
    "wgl-104": "WGL-104",
    "tri-city": "WGL-101",
    "express": "WGL-101"
}

BUS_SYNONYMS = {
    "ts03-z-101": "TS03-Z-101",
    "bus 101": "TS03-Z-101",
    "bus101": "TS03-Z-101",
    "101": "TS03-Z-101",
    "ts03-z-102": "TS03-Z-102",
    "bus 102": "TS03-Z-102",
    "bus102": "TS03-Z-102",
    "ts03-z-201": "TS03-Z-201",
    "bus 201": "TS03-Z-201",
    "ts03-z-202": "TS03-Z-202",
    "bus 202": "TS03-Z-202",
    "ts03-z-301": "TS03-Z-301",
    "bus 301": "TS03-Z-301",
    "ts03-z-401": "TS03-Z-401",
    "bus 401": "TS03-Z-401"
}

class NLPAssistant:
    def __init__(self, db: Session):
        self.db = db
        self.occ_service = OccupancyService(db)

    def extract_intent(self, text: str) -> str:
        """Classify user intent using rule-based keyword & pattern scoring."""
        t = text.lower()

        # 1. Alternative bus recommendation
        if any(w in t for w in ["alternative", "which bus instead", "other bus", "which bus should i", "bus should i consider", "better seat", "if crowded", "if it is crowded"]):
            return "alternative_bus"

        # 2. Seat availability
        if any(w in t for w in ["seat", "seats", "vacant", "empty", "will i get a seat", "available seat", "sit down"]):
            return "seat_availability"

        # 3. Predicted occupancy / forecast
        if any(w in t for w in ["predicted", "prediction", "forecast", "will it be crowded", "upcoming stop", "next stop", "at this stop"]):
            return "predicted_occupancy"

        # 4. Current occupancy
        if any(w in t for w in ["how many passenger", "occupancy", "how crowded", "is it crowded", "crowded", "current crowd", "rush", "crowd level", "people onboard", "how full"]):
            return "current_occupancy"

        # 5. Schedule / timing lookup
        if any(w in t for w in ["schedule", "timing", "time", "when does", "timetable", "departure", "arrival", "frequency"]):
            return "schedule_lookup"

        # 6. Route lookup
        if any(w in t for w in ["route", "how to go", "how to reach", "bus from", "goes to", "direction", "via"]):
            return "route_lookup"

        # 7. Stop lookup
        if any(w in t for w in ["stop", "station", "where is", "nearest stop", "bus stand", "bay"]):
            return "stop_lookup"

        return "general_help"

    def extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract transit entities: bus_id, route_id, stop_name, stop_id, time."""
        t = text.lower()
        entities = {
            "bus_id": None,
            "route_id": None,
            "stop_id": None,
            "stop_name": None,
            "time_expression": None
        }

        # Bus pattern
        bus_match = re.search(r"(ts\s*03[\s\-]*[a-z][\s\-]*\d{3}|bus\s*\d{3})", t)
        if bus_match:
            raw = bus_match.group(1).replace(" ", "").upper()
            if raw.startswith("BUS"):
                raw_num = raw.replace("BUS", "")
                entities["bus_id"] = f"TS03-Z-{raw_num}"
            else:
                entities["bus_id"] = raw
        else:
            # Check bus synonyms
            for kw, b_id in BUS_SYNONYMS.items():
                if kw in t:
                    entities["bus_id"] = b_id
                    break

        # Stop matching from dictionary
        for keyword, s_id in LANDMARK_SYNONYMS.items():
            if re.search(rf"\b{re.escape(keyword)}\b", t):
                entities["stop_id"] = s_id
                st = self.db.query(Stop).filter(Stop.stop_id == s_id).first()
                if st:
                    entities["stop_name"] = st.stop_name
                break

        # Route matching
        for keyword, r_id in ROUTE_SYNONYMS.items():
            if re.search(rf"\b{re.escape(keyword)}\b", t):
                entities["route_id"] = r_id
                break

        # Time extraction
        time_match = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b", t)
        if time_match and any(c in time_match.group(1).lower() for c in [":", "am", "pm"]):
            entities["time_expression"] = time_match.group(1)

        return entities

    def answer_query(
        self,
        query: str,
        preferred_bus_id: Optional[str] = None,
        preferred_stop_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute RAG pipeline:
        Intent & Entity Extraction -> Grounded DB Retrieval -> Answer Construction -> Provenance Badging
        """
        intent = self.extract_intent(query)
        entities = self.extract_entities(query)

        # Context overrides
        if not entities["bus_id"] and preferred_bus_id:
            entities["bus_id"] = preferred_bus_id
        if not entities["stop_id"] and preferred_stop_id:
            entities["stop_id"] = preferred_stop_id
            st = self.db.query(Stop).filter(Stop.stop_id == preferred_stop_id).first()
            if st:
                entities["stop_name"] = st.stop_name

        grounded_records = []
        answer = ""
        provenance = "OFFICIAL_GTFS"
        suggested_queries = []

        # -------------------------------------------------------------
        # 1. INTENT: SEAT AVAILABILITY
        # -------------------------------------------------------------
        if intent == "seat_availability":
            target_bus_id = entities["bus_id"] or "TS03-Z-101"
            bus = self.db.query(Bus).filter(Bus.bus_id == target_bus_id).first()
            if not bus:
                return {
                    "query": query,
                    "intent": intent,
                    "entities": entities,
                    "answer": f"Bus {target_bus_id} was not found. Active buses in Warangal include TS03-Z-101, TS03-Z-102, TS03-Z-201, TS03-Z-202, TS03-Z-301, and TS03-Z-401.",
                    "grounded_records": [],
                    "source_attribution": "SIMULATED_LEDGER",
                    "llm_assisted": False,
                    "timestamp": utc_now()
                }

            avail = max(0, bus.capacity - bus.current_occupancy)
            crowd = calculate_crowding_level(bus.current_occupancy, bus.capacity)
            last_stop_label = bus.last_stop.stop_name if bus.last_stop else "Kazipet Junction"

            if entities["stop_id"]:
                # Stop-specific seat prediction
                route_stops = []
                if bus.route_id:
                    trip = self.db.query(Trip).filter(Trip.route_id == bus.route_id).first()
                    if trip:
                        sts = (
                            self.db.query(StopTime)
                            .filter(StopTime.trip_id == trip.trip_id)
                            .order_by(StopTime.stop_sequence.asc())
                            .all()
                        )
                        route_stops = [s.stop_id for s in sts]

                pred = ml_predictor.predict_occupancy(
                    prior_occupancy=bus.current_occupancy,
                    bus_capacity=bus.capacity,
                    current_stop_id=bus.last_stop_id or "WGL_KZP_RLY",
                    target_stop_id=entities["stop_id"],
                    route_stops=route_stops
                )

                target_name = entities["stop_name"] or entities["stop_id"]
                pred_avail = pred["predicted_available_seats"]

                if pred_avail >= 15:
                    seat_verdict = f"High probability of securing a seat! Around {pred_avail} seats are forecasted to be available."
                elif pred_avail >= 5:
                    seat_verdict = f"Moderate chance of a seat (~{pred_avail} seats forecasted). Arrive slightly early at the stop."
                else:
                    seat_verdict = f"Low chance of a seated spot (only ~{pred_avail} seats estimated). Expect standing room."

                answer = (
                    f"**Seat Availability at {target_name}:**\n\n"
                    f"- **Approaching Bus:** {bus.bus_id} (Route {bus.route_id})\n"
                    f"- **Current State:** {bus.current_occupancy}/{bus.capacity} passengers onboard at {last_stop_label} ({avail} seats currently open).\n"
                    f"- **Predicted Status at {target_name}:** {pred['predicted_occupancy']}/{bus.capacity} passengers ({pred_avail} estimated seats, {pred['predicted_crowding_level']} crowding).\n\n"
                    f"**Verdict:** {seat_verdict}\n\n"
                    f"*Note: Forecast generated via {pred['model_name']} (confidence score: {int(pred['confidence_score']*100)}%).*"
                )
                provenance = "ML_SIMULATION_CALIBRATED"
                grounded_records.append({"bus_id": bus.bus_id, "pred_occupancy": pred["predicted_occupancy"], "pred_seats": pred_avail, "model": pred["model_name"]})
            else:
                answer = (
                    f"**Bus {bus.bus_id} Seat Availability:**\n\n"
                    f"- **Current Occupancy:** {bus.current_occupancy} passengers onboard out of {bus.capacity} seats ({avail} vacant seats).\n"
                    f"- **Crowd Level:** {crowd}\n"
                    f"- **Last Verified Stop:** {last_stop_label}\n\n"
                    f"{'Plenty of seats are available right now.' if avail > 15 else 'Seats are filling up quickly; consider boarding promptly or checking the next bus.'}"
                )
                provenance = "SIMULATED_LEDGER"
                grounded_records.append({"bus_id": bus.bus_id, "occupancy": bus.current_occupancy, "capacity": bus.capacity, "available_seats": avail})

        # -------------------------------------------------------------
        # 2. INTENT: CURRENT OCCUPANCY
        # -------------------------------------------------------------
        elif intent == "current_occupancy":
            target_bus_id = entities["bus_id"] or "TS03-Z-101"
            bus = self.db.query(Bus).filter(Bus.bus_id == target_bus_id).first()
            if not bus:
                answer = f"Could not find bus {target_bus_id}. Please check the bus number (e.g. TS03-Z-101, TS03-Z-201)."
            else:
                avail = max(0, bus.capacity - bus.current_occupancy)
                crowd = calculate_crowding_level(bus.current_occupancy, bus.capacity)
                stop_label = bus.last_stop.stop_name if bus.last_stop else "terminal"
                answer = (
                    f"**Current Occupancy for Bus {bus.bus_id}:**\n\n"
                    f"- **Passengers Onboard:** {bus.current_occupancy} / {bus.capacity} ({crowd})\n"
                    f"- **Available Seats:** {avail}\n"
                    f"- **Assigned Route:** {bus.route.route_long_name if bus.route else bus.route_id}\n"
                    f"- **Latest Location:** {stop_label}\n"
                    f"- **Data Source:** Simulated event ledger (reproducible live telemetry simulation)."
                )
                provenance = "SIMULATED_LEDGER"
                grounded_records.append({"bus_id": bus.bus_id, "occupancy": bus.current_occupancy, "capacity": bus.capacity})

        # -------------------------------------------------------------
        # 3. INTENT: PREDICTED OCCUPANCY
        # -------------------------------------------------------------
        elif intent == "predicted_occupancy":
            target_bus_id = entities["bus_id"] or "TS03-Z-101"
            target_stop_id = entities["stop_id"] or "WGL_HNK_BS"
            bus = self.db.query(Bus).filter(Bus.bus_id == target_bus_id).first()
            stop = self.db.query(Stop).filter(Stop.stop_id == target_stop_id).first()

            if bus and stop:
                trip = self.db.query(Trip).filter(Trip.route_id == bus.route_id).first()
                route_stops = []
                if trip:
                    sts = (
                        self.db.query(StopTime)
                        .filter(StopTime.trip_id == trip.trip_id)
                        .order_by(StopTime.stop_sequence.asc())
                        .all()
                    )
                    route_stops = [s.stop_id for s in sts]

                pred = ml_predictor.predict_occupancy(
                    prior_occupancy=bus.current_occupancy,
                    bus_capacity=bus.capacity,
                    current_stop_id=bus.last_stop_id or "WGL_KZP_RLY",
                    target_stop_id=target_stop_id,
                    route_stops=route_stops,
                    target_time_str=entities.get("time_expression")
                )

                answer = (
                    f"**ML Occupancy Forecast for Bus {bus.bus_id} at {stop.stop_name}:**\n\n"
                    f"- **Current Count:** {bus.current_occupancy} passengers (at {bus.last_stop.stop_name if bus.last_stop else 'start'})\n"
                    f"- **Predicted Occupancy:** **{pred['predicted_occupancy']} / {bus.capacity}** passengers\n"
                    f"- **Estimated Available Seats:** {pred['predicted_available_seats']}\n"
                    f"- **Forecasted Crowding Level:** **{pred['predicted_crowding_level']}**\n"
                    f"- **Baseline Comparison:** {pred['baseline_occupancy']} passengers\n"
                    f"- **Confidence Score:** {int(pred['confidence_score'] * 100)}%\n\n"
                    f"*Methodology: {pred['model_name']}. Evaluated on peak/off-peak stop sequence features.*"
                )
                provenance = "ML_SIMULATION_CALIBRATED"
                grounded_records.append(pred)
            else:
                answer = "Please specify a valid bus ID and stop (for example: *'Predict occupancy for bus TS03-Z-101 at NIT Warangal'*)."

        # -------------------------------------------------------------
        # 4. INTENT: ALTERNATIVE BUS RECOMMENDATION
        # -------------------------------------------------------------
        elif intent == "alternative_bus":
            current_bus_id = entities["bus_id"] or "TS03-Z-101"
            curr_bus = self.db.query(Bus).filter(Bus.bus_id == current_bus_id).first()

            # Find other buses on the same route or connecting routes
            other_buses = (
                self.db.query(Bus)
                .filter(Bus.bus_id != current_bus_id, Bus.status == "ACTIVE")
                .all()
            )

            # Sort by vacant seats
            sorted_buses = sorted(
                other_buses,
                key=lambda b: (b.capacity - b.current_occupancy),
                reverse=True
            )

            if sorted_buses:
                alt = sorted_buses[0]
                alt_avail = max(0, alt.capacity - alt.current_occupancy)
                alt_stop = alt.last_stop.stop_name if alt.last_stop else "En route"
                answer = (
                    f"**Alternative Bus Recommendation:**\n\n"
                    f"If **{current_bus_id}** is crowded, consider:\n\n"
                    f"- **Recommended Bus:** **{alt.bus_id}** (Route {alt.route_id})\n"
                    f"- **Current Vacancy:** **{alt_avail} seats available** ({alt.current_occupancy}/{alt.capacity} onboard, {calculate_crowding_level(alt.current_occupancy, alt.capacity)} crowd)\n"
                    f"- **Current Location:** {alt_stop}\n\n"
                    f"Other available alternatives:\n"
                )
                for b in sorted_buses[1:3]:
                    v = max(0, b.capacity - b.current_occupancy)
                    answer += f"  - Bus **{b.bus_id}** (Route {b.route_id}): {v} seats open at {b.last_stop.stop_name if b.last_stop else 'stop'}\n"
                provenance = "SIMULATED_LEDGER"
            else:
                answer = "No other active buses are currently tracked on this route."

        # -------------------------------------------------------------
        # 5. INTENT: SCHEDULE LOOKUP
        # -------------------------------------------------------------
        elif intent == "schedule_lookup":
            route_id = entities["route_id"] or "WGL-101"
            route = self.db.query(Route).filter(Route.route_id == route_id).first()
            if not route:
                answer = f"Route {route_id} was not found in the official schedule database."
            else:
                trips = self.db.query(Trip).filter(Trip.route_id == route_id).limit(4).all()
                answer = (
                    f"**Official GTFS Schedule for Route {route.route_short_name} ({route.route_long_name}):**\n\n"
                    f"- **Agency:** {route.agency_id}\n"
                    f"- **Region:** {route.region}\n\n"
                    f"**Upcoming Scheduled Departures:**\n"
                )
                for tr in trips:
                    st_first = (
                        self.db.query(StopTime)
                        .filter(StopTime.trip_id == tr.trip_id)
                        .order_by(StopTime.stop_sequence.asc())
                        .first()
                    )
                    st_last = (
                        self.db.query(StopTime)
                        .filter(StopTime.trip_id == tr.trip_id)
                        .order_by(StopTime.stop_sequence.desc())
                        .first()
                    )
                    dep_time = st_first.departure_time if st_first else "N/A"
                    arr_time = st_last.arrival_time if st_last else "N/A"
                    answer += f"- **Trip {tr.trip_short_name or tr.trip_id}:** Departs at **{dep_time}**, reaches terminus at **{arr_time}**\n"
                    grounded_records.append({"trip_id": tr.trip_id, "departure": dep_time, "arrival": arr_time})

                answer += "\n*Note: Timetable schedules represent planned GTFS timings, not real-time GPS telemetry.*"
                provenance = "OFFICIAL_GTFS"

        # -------------------------------------------------------------
        # 6. INTENT: ROUTE LOOKUP
        # -------------------------------------------------------------
        elif intent == "route_lookup":
            search_term = entities["route_id"] or "WGL"
            routes = self.db.query(Route).filter(
                or_(Route.route_id.contains(search_term), Route.route_long_name.contains(search_term))
            ).limit(4).all()

            if routes:
                answer = f"**Matching Transit Routes for '{search_term}':**\n\n"
                for r in routes:
                    answer += f"- **Route {r.route_short_name}:** {r.route_long_name} ({r.region})\n"
                    grounded_records.append({"route_id": r.route_id, "name": r.route_short_name, "region": r.region})
                provenance = "OFFICIAL_GTFS"
            else:
                answer = f"No routes found matching '{search_term}'. Available Warangal routes: 101 (Tri-City Express), 102 (Kakatiya University), 103 (Fort Warangal), 104 (Heritage Circular)."

        # -------------------------------------------------------------
        # 7. INTENT: STOP LOOKUP
        # -------------------------------------------------------------
        elif intent == "stop_lookup":
            stop_id = entities["stop_id"] or "WGL_NIT_MAIN"
            stop = self.db.query(Stop).filter(Stop.stop_id == stop_id).first()
            if stop:
                answer = (
                    f"**Transit Stop Information — {stop.stop_name}:**\n\n"
                    f"- **Stop ID:** `{stop.stop_id}`\n"
                    f"- **Description:** {stop.stop_desc or 'Public Transit Stop'}\n"
                    f"- **Coordinates:** Latitude {stop.stop_lat:.4f}, Longitude {stop.stop_lon:.4f}\n"
                    f"- **Region:** {stop.region} ({'Sample Warangal Hub' if stop.is_sample else 'Official TGSRTC'})\n"
                )
                grounded_records.append({"stop_id": stop.stop_id, "name": stop.stop_name, "lat": stop.stop_lat, "lon": stop.stop_lon})
                provenance = "OFFICIAL_GTFS"
            else:
                answer = "Stop could not be located. Try searching for Kazipet, NIT Warangal, Subedari, Hanamkonda Bus Station, or MGM Hospital."

        # -------------------------------------------------------------
        # 8. GENERAL HELP
        # -------------------------------------------------------------
        else:
            answer = (
                "👋 **Welcome to the AI Transportation Assistant for Warangal!**\n\n"
                "I can assist you with:\n"
                "1. **Seat Availability:** *'Will I get a seat on bus TS03-Z-101?'* or *'Seats at NIT Warangal stop?'*\n"
                "2. **Occupancy:** *'How crowded is bus 101 right now?'*\n"
                "3. **Downstream ML Predictions:** *'What is the predicted occupancy at Hanamkonda Bus Station?'*\n"
                "4. **Alternative Buses:** *'Which bus should I consider if the approaching bus is full?'*\n"
                "5. **Schedules & Routes:** *'What is the schedule for route WGL-101?'* or *'Find stops near Kazipet'*\n\n"
                "All answers are grounded in official GTFS timetables, simulated event ledgers, and Scikit-Learn ML forecasts."
            )

        return {
            "query": query,
            "intent": intent,
            "entities": entities,
            "answer": answer,
            "grounded_records": grounded_records,
            "source_attribution": provenance,
            "llm_assisted": False,
            "timestamp": utc_now()
        }
