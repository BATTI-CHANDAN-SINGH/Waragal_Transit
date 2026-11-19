import os
import uuid
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.database import engine, Base, SessionLocal
from backend.app.models import (
    Route, Stop, Trip, StopTime, Bus, OccupancyEvent, OccupancySnapshot,
    Notification, SystemMetadata
)

def utc_now():
    return datetime.now(timezone.utc)

# -------------------------------------------------------------
# Curated Warangal Tri-City Transit Corridor Dataset
# Real coordinates, authentic stops, and regional TS03 fleet
# -------------------------------------------------------------
WARANGAL_STOPS = [
    {
        "stop_id": "WGL_KZP_RLY",
        "stop_name": "Kazipet Railway Junction",
        "stop_desc": "Major railway junction, platform concourse bus bay",
        "stop_lat": 17.9785,
        "stop_lon": 79.5186,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_NIT_MAIN",
        "stop_name": "NIT Warangal Main Gate",
        "stop_desc": "National Institute of Technology academic zone & student stop",
        "stop_lat": 17.9837,
        "stop_lon": 79.5310,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_SUBEDARI",
        "stop_name": "Subedari Bus Stop",
        "stop_desc": "Collectorate office, district courts, commercial hub",
        "stop_lat": 17.9942,
        "stop_lon": 79.5518,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_HNK_BS",
        "stop_name": "Hanamkonda Bus Station (HBS)",
        "stop_desc": "Central TGSRTC terminal, platforms 1-12, Tri-city hub",
        "stop_lat": 18.0073,
        "stop_lon": 79.5639,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_BHADRAKALI",
        "stop_name": "Bhadrakali Temple Arch",
        "stop_desc": "Historic lake precinct and temple entrance",
        "stop_lat": 18.0016,
        "stop_lon": 79.5760,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_MULUGU_X",
        "stop_name": "Mulugu X Road",
        "stop_desc": "Junction connecting Kakatiya University and Mulugu highway",
        "stop_lat": 18.0125,
        "stop_lon": 79.5850,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_KU_GATE",
        "stop_name": "Kakatiya University 1st Gate",
        "stop_desc": "KU campus entrance, university student commute stop",
        "stop_lat": 18.0264,
        "stop_lon": 79.5936,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_MGM_HOSP",
        "stop_name": "MGM Hospital Circle",
        "stop_desc": "Mahatma Gandhi Memorial Hospital health corridor",
        "stop_lat": 17.9984,
        "stop_lon": 79.5976,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_STN_MAIN",
        "stop_name": "Warangal Railway Station",
        "stop_desc": "Warangal central railway terminus & market junction",
        "stop_lat": 17.9698,
        "stop_lon": 79.6052,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    },
    {
        "stop_id": "WGL_FORT",
        "stop_name": "Fort Warangal Historical Gate",
        "stop_desc": "Kakatiya Dynasty archaeological site & southern terminus",
        "stop_lat": 17.9543,
        "stop_lon": 79.6174,
        "zone_id": "WARANGAL_TRI_CITY",
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE"
    }
]

WARANGAL_ROUTES = [
    {
        "route_id": "WGL-101",
        "route_short_name": "101",
        "route_long_name": "Kazipet Junction to Warangal Station via Hanamkonda (Tri-City Express)",
        "agency_id": "TGSRTC_WARANGAL",
        "route_type": 3,
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE",
        "stops": ["WGL_KZP_RLY", "WGL_NIT_MAIN", "WGL_SUBEDARI", "WGL_HNK_BS", "WGL_MGM_HOSP", "WGL_STN_MAIN"],
        "trip_prefix": "TRIP_WGL101",
        "frequencies": ["06:30:00", "07:15:00", "08:00:00", "08:45:00", "09:30:00", "11:00:00", "13:30:00", "16:00:00", "17:30:00", "18:45:00", "20:00:00"]
    },
    {
        "route_id": "WGL-102",
        "route_short_name": "102",
        "route_long_name": "Kazipet Junction to Kakatiya University via NIT & Subedari",
        "agency_id": "TGSRTC_WARANGAL",
        "route_type": 3,
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE",
        "stops": ["WGL_KZP_RLY", "WGL_NIT_MAIN", "WGL_SUBEDARI", "WGL_HNK_BS", "WGL_MULUGU_X", "WGL_KU_GATE"],
        "trip_prefix": "TRIP_WGL102",
        "frequencies": ["07:00:00", "08:15:00", "09:00:00", "10:15:00", "12:00:00", "14:30:00", "16:45:00", "18:00:00", "19:15:00"]
    },
    {
        "route_id": "WGL-103",
        "route_short_name": "103",
        "route_long_name": "Hanamkonda Bus Station to Fort Warangal via MGM & Warangal Station",
        "agency_id": "TGSRTC_WARANGAL",
        "route_type": 3,
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE",
        "stops": ["WGL_HNK_BS", "WGL_MGM_HOSP", "WGL_STN_MAIN", "WGL_FORT"],
        "trip_prefix": "TRIP_WGL103",
        "frequencies": ["06:45:00", "08:30:00", "10:00:00", "11:45:00", "14:00:00", "16:15:00", "17:45:00", "19:30:00"]
    },
    {
        "route_id": "WGL-104",
        "route_short_name": "104",
        "route_long_name": "Tri-City Heritage Circular (Kazipet - Bhadrakali - Fort Warangal)",
        "agency_id": "TGSRTC_WARANGAL",
        "route_type": 3,
        "region": "WARANGAL",
        "is_sample": True,
        "data_provenance": "WARANGAL_REGIONAL_SAMPLE",
        "stops": ["WGL_KZP_RLY", "WGL_NIT_MAIN", "WGL_BHADRAKALI", "WGL_MGM_HOSP", "WGL_STN_MAIN", "WGL_FORT"],
        "trip_prefix": "TRIP_WGL104",
        "frequencies": ["07:30:00", "09:15:00", "11:30:00", "15:00:00", "17:00:00", "19:00:00"]
    }
]

WARANGAL_BUSES = [
    {
        "bus_id": "TS03-Z-101",
        "route_id": "WGL-101",
        "capacity": 50,
        "current_occupancy": 18,
        "last_stop_id": "WGL_KZP_RLY",
        "status": "ACTIVE"
    },
    {
        "bus_id": "TS03-Z-102",
        "route_id": "WGL-101",
        "capacity": 45,
        "current_occupancy": 38,
        "last_stop_id": "WGL_NIT_MAIN",
        "status": "ACTIVE"
    },
    {
        "bus_id": "TS03-Z-201",
        "route_id": "WGL-102",
        "capacity": 50,
        "current_occupancy": 24,
        "last_stop_id": "WGL_SUBEDARI",
        "status": "ACTIVE"
    },
    {
        "bus_id": "TS03-Z-202",
        "route_id": "WGL-102",
        "capacity": 42,
        "current_occupancy": 40,
        "last_stop_id": "WGL_HNK_BS",
        "status": "ACTIVE"
    },
    {
        "bus_id": "TS03-Z-301",
        "route_id": "WGL-103",
        "capacity": 50,
        "current_occupancy": 12,
        "last_stop_id": "WGL_HNK_BS",
        "status": "ACTIVE"
    },
    {
        "bus_id": "TS03-Z-401",
        "route_id": "WGL-104",
        "capacity": 45,
        "current_occupancy": 20,
        "last_stop_id": "WGL_BHADRAKALI",
        "status": "ACTIVE"
    }
]

def calculate_crowding(occupancy: int, capacity: int) -> str:
    ratio = occupancy / max(1, capacity)
    if ratio >= 0.95:
        return "FULL"
    elif ratio >= 0.75:
        return "HIGH"
    elif ratio >= 0.45:
        return "MODERATE"
    return "LOW"

def init_database_tables():
    """Create all SQLite database tables using SQLAlchemy declarative base."""
    Base.metadata.create_all(bind=engine)

def seed_warangal_transit_feed(db: Session):
    """Seed the Warangal Tri-City transit network."""
    # 1. Stops
    for stop_data in WARANGAL_STOPS:
        existing = db.query(Stop).filter(Stop.stop_id == stop_data["stop_id"]).first()
        if not existing:
            stop = Stop(**stop_data)
            db.add(stop)
    db.commit()

    # 2. Routes & Trips & StopTimes
    for r_info in WARANGAL_ROUTES:
        existing_route = db.query(Route).filter(Route.route_id == r_info["route_id"]).first()
        if not existing_route:
            route = Route(
                route_id=r_info["route_id"],
                route_short_name=r_info["route_short_name"],
                route_long_name=r_info["route_long_name"],
                agency_id=r_info["agency_id"],
                route_type=r_info["route_type"],
                region=r_info["region"],
                is_sample=r_info["is_sample"],
                data_provenance=r_info["data_provenance"]
            )
            db.add(route)
            db.flush()

        # Seed Trips and StopTimes for each scheduled frequency
        stop_ids = r_info["stops"]
        for idx, freq in enumerate(r_info["frequencies"]):
            trip_id = f"{r_info['trip_prefix']}_{idx+1:02d}"
            existing_trip = db.query(Trip).filter(Trip.trip_id == trip_id).first()
            if not existing_trip:
                trip = Trip(
                    trip_id=trip_id,
                    route_id=r_info["route_id"],
                    service_id="MTWTFSS",
                    direction_id=0,
                    trip_short_name=f"{r_info['route_short_name']} Regular {freq[:5]}",
                    region="WARANGAL",
                    data_provenance="WARANGAL_REGIONAL_SAMPLE"
                )
                db.add(trip)
                db.flush()

                # Generate realistic stop arrival sequences (6 to 8 minutes apart)
                base_hour = int(freq.split(":")[0])
                base_min = int(freq.split(":")[1])
                for seq, s_id in enumerate(stop_ids, start=1):
                    min_offset = base_min + (seq - 1) * 7
                    curr_hour = (base_hour + min_offset // 60) % 24
                    curr_min = min_offset % 60
                    t_str = f"{curr_hour:02d}:{curr_min:02d}:00"

                    st = StopTime(
                        trip_id=trip_id,
                        stop_sequence=seq,
                        stop_id=s_id,
                        arrival_time=t_str,
                        departure_time=t_str
                    )
                    db.add(st)
    db.commit()

    # 3. Buses
    for b_info in WARANGAL_BUSES:
        existing_bus = db.query(Bus).filter(Bus.bus_id == b_info["bus_id"]).first()
        if not existing_bus:
            crowd = calculate_crowding(b_info["current_occupancy"], b_info["capacity"])
            bus = Bus(
                bus_id=b_info["bus_id"],
                route_id=b_info["route_id"],
                capacity=b_info["capacity"],
                current_occupancy=b_info["current_occupancy"],
                last_stop_id=b_info["last_stop_id"],
                status=b_info["status"],
                crowding_level=crowd,
                last_updated=utc_now()
            )
            db.add(bus)
            db.flush()

            # Record initial occupancy event ledger entry
            avail = max(0, b_info["capacity"] - b_info["current_occupancy"])
            initial_event = OccupancyEvent(
                event_id=f"INIT_{b_info['bus_id']}_{uuid.uuid4().hex[:8]}",
                bus_id=b_info["bus_id"],
                stop_id=b_info["last_stop_id"],
                boarded=b_info["current_occupancy"],
                alighted=0,
                occupancy_before=0,
                occupancy_after=b_info["current_occupancy"],
                available_seats=avail,
                net_change=b_info["current_occupancy"],
                timestamp=utc_now(),
                is_simulated=True,
                data_provenance="SIMULATED_TICKET_MACHINE"
            )
            db.add(initial_event)
    db.commit()

def ingest_tgsrtc_gtfs_dataset(db: Session, max_trips: int = 1500) -> dict:
    """
    Ingest authentic TGSRTC Open Data GTFS files:
    - stops.txt (all stops)
    - routes.txt (all routes)
    - trips.txt & stop_times.txt (selected representative high-volume commuter lines)
    """
    gtfs_dir = settings.GTFS_DATA_DIR
    if not os.path.isabs(gtfs_dir):
        # Resolve relative to current working directory or file directory
        possible_dirs = [
            os.path.abspath(gtfs_dir),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", gtfs_dir)),
            os.path.abspath(os.path.join(os.getcwd(), gtfs_dir)),
            "D:\\General\\7th Sem 2025-26\\Natural Language Processing (NLP)\\Project\\Telangana_opendata_gtfs_TGSRTC_26_June_2026"
        ]
        for p in possible_dirs:
            if os.path.exists(p):
                gtfs_dir = p
                break

    summary = {
        "stops_imported": 0,
        "routes_imported": 0,
        "trips_imported": 0,
        "stop_times_imported": 0,
        "source_found": False,
        "gtfs_dir": gtfs_dir
    }

    if not os.path.exists(gtfs_dir):
        return summary

    summary["source_found"] = True

    # 1. Ingest stops.txt
    stops_file = os.path.join(gtfs_dir, "stops.txt")
    if os.path.exists(stops_file):
        df_stops = pd.read_csv(stops_file)
        existing_stop_ids = {s[0] for s in db.query(Stop.stop_id).all()}
        stops_to_add = []
        for _, row in df_stops.iterrows():
            sid = str(row["stop_id"])
            if sid not in existing_stop_ids:
                stops_to_add.append(
                    Stop(
                        stop_id=sid,
                        stop_name=str(row["stop_name"]),
                        stop_desc=str(row.get("stop_desc", "")),
                        stop_lat=float(row["stop_lat"]),
                        stop_lon=float(row["stop_lon"]),
                        zone_id=str(row.get("zone_id", "")),
                        region="TGSRTC_STATEWIDE",
                        is_sample=False,
                        data_provenance="OFFICIAL_GTFS"
                    )
                )
                existing_stop_ids.add(sid)
        if stops_to_add:
            db.bulk_save_objects(stops_to_add)
            db.commit()
            summary["stops_imported"] = len(stops_to_add)

    # 2. Ingest routes.txt
    routes_file = os.path.join(gtfs_dir, "routes.txt")
    if os.path.exists(routes_file):
        df_routes = pd.read_csv(routes_file)
        existing_route_ids = {r[0] for r in db.query(Route.route_id).all()}
        routes_to_add = []
        for _, row in df_routes.iterrows():
            rid = str(row["route_id"])
            if rid not in existing_route_ids:
                routes_to_add.append(
                    Route(
                        route_id=rid,
                        route_short_name=str(row.get("route_short_name", rid)),
                        route_long_name=str(row.get("route_long_name", f"TGSRTC Route {rid}")),
                        agency_id=str(row.get("agency_id", "TGSRTC")),
                        route_type=int(row.get("route_type", 3)),
                        region="TGSRTC_STATEWIDE",
                        is_sample=False,
                        data_provenance="OFFICIAL_GTFS"
                    )
                )
                existing_route_ids.add(rid)
        if routes_to_add:
            db.bulk_save_objects(routes_to_add)
            db.commit()
            summary["routes_imported"] = len(routes_to_add)

    # 3. Ingest selected trips & stop_times (representative subset to maintain rapid querying)
    trips_file = os.path.join(gtfs_dir, "trips.txt")
    stop_times_file = os.path.join(gtfs_dir, "stop_times.txt")
    if os.path.exists(trips_file) and os.path.exists(stop_times_file):
        df_trips = pd.read_csv(trips_file)
        existing_trip_ids = {t[0] for t in db.query(Trip.trip_id).all()}

        df_trips_sample = df_trips.head(max_trips)
        trips_to_add = []
        selected_trip_ids = set()

        for _, row in df_trips_sample.iterrows():
            tid = str(row["trip_id"])
            if tid not in existing_trip_ids:
                trips_to_add.append(
                    Trip(
                        trip_id=tid,
                        route_id=str(row["route_id"]),
                        service_id=str(row.get("service_id", "MTWTFSS")),
                        direction_id=int(row.get("direction_id", 0)),
                        trip_short_name=str(row.get("trip_short_name", f"Trip {tid}")),
                        region="TGSRTC_STATEWIDE",
                        data_provenance="OFFICIAL_GTFS"
                    )
                )
                selected_trip_ids.add(tid)

        if trips_to_add:
            db.bulk_save_objects(trips_to_add)
            db.commit()
            summary["trips_imported"] = len(trips_to_add)

        # Ingest stop times for selected trips
        chunks = pd.read_csv(stop_times_file, chunksize=50000)
        stop_times_to_add = []
        valid_stop_ids = {s[0] for s in db.query(Stop.stop_id).all()}

        for chunk in chunks:
            chunk_filtered = chunk[chunk["trip_id"].astype(str).isin(selected_trip_ids)]
            for _, row in chunk_filtered.iterrows():
                sid = str(row["stop_id"])
                if sid in valid_stop_ids:
                    stop_times_to_add.append(
                        StopTime(
                            trip_id=str(row["trip_id"]),
                            stop_sequence=int(row["stop_sequence"]),
                            stop_id=sid,
                            arrival_time=str(row["arrival_time"]),
                            departure_time=str(row["departure_time"])
                        )
                    )
            if len(stop_times_to_add) >= 50000:
                break

        if stop_times_to_add:
            db.bulk_save_objects(stop_times_to_add)
            db.commit()
            summary["stop_times_imported"] = len(stop_times_to_add)

    # 4. Save metadata record
    meta = db.query(SystemMetadata).filter(SystemMetadata.key == "TGSRTC_GTFS_STATUS").first()
    status_str = f"Ingested {summary['routes_imported']} routes, {summary['stops_imported']} stops, {summary['trips_imported']} trips from {gtfs_dir}"
    if not meta:
        meta = SystemMetadata(
            key="TGSRTC_GTFS_STATUS",
            value=status_str
        )
        db.add(meta)
    else:
        meta.value = status_str
    db.commit()

    return summary

def run_full_ingestion():
    """Execute complete ingestion pipeline: schema creation, Warangal seed, and TGSRTC data import."""
    print("=" * 65)
    print("AI Transportation System — Data Ingestion Pipeline")
    print("Target: Warangal, Telangana, India & Statewide TGSRTC Feed")
    print("=" * 65)

    print("1. Initializing database schema...")
    init_database_tables()
    print("   Database schema created successfully.")

    db = SessionLocal()
    try:
        print("2. Seeding Warangal Tri-City Transit Network...")
        seed_warangal_transit_feed(db)
        print("   Warangal stops, routes, trips, and initial bus fleet seeded.")

        print("3. Ingesting TGSRTC official GTFS dataset...")
        summary = ingest_tgsrtc_gtfs_dataset(db)
        print(f"   GTFS source path: {summary['gtfs_dir']}")
        print(f"   GTFS source found: {summary['source_found']}")
        print(f"   Stops imported: {summary['stops_imported']}")
        print(f"   Routes imported: {summary['routes_imported']}")
        print(f"   Trips imported: {summary['trips_imported']}")
        print(f"   Stop times imported: {summary['stop_times_imported']}")

        total_routes = db.query(Route).count()
        total_stops = db.query(Stop).count()
        total_buses = db.query(Bus).count()
        print(f"\nFinal Ingestion Summary:")
        print(f"   Total Routes in DB: {total_routes}")
        print(f"   Total Stops in DB:  {total_stops}")
        print(f"   Total Buses in DB:  {total_buses}")
        print("=" * 65)
    finally:
        db.close()

if __name__ == "__main__":
    run_full_ingestion()
