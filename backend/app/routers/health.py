from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models import Route, Stop, Bus, SystemMetadata
from backend.app.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["System Health"])

@router.get("/health", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)):
    """System health check and dataset inventory."""
    total_routes = db.query(Route).count()
    total_stops = db.query(Stop).count()
    total_buses = db.query(Bus).count()

    sources = ["Curated Warangal Tri-City Transit Corridor (TS03 Fleet)"]
    meta = db.query(SystemMetadata).filter(SystemMetadata.key == "TGSRTC_GTFS_STATUS").first()
    if meta:
        sources.append(f"Official TGSRTC GTFS Feed ({meta.value})")

    return HealthResponse(
        status="healthy",
        target_location=settings.TARGET_LOCATION,
        target_region=settings.TARGET_REGION,
        total_routes=total_routes,
        total_stops=total_stops,
        total_buses=total_buses,
        data_sources=sources,
        timestamp=datetime.now(timezone.utc)
    )
