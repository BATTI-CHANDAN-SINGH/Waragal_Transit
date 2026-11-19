import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str = "sqlite:///./data/transit.sqlite"
    
    # GTFS data source path
    GTFS_DATA_DIR: str = "../Project/Telangana_opendata_gtfs_TGSRTC_26_June_2026"
    
    # ML Artifacts
    ML_MODEL_PATH: str = "./ml_artifacts/occupancy_predictor.joblib"
    ML_METRICS_PATH: str = "./ml_artifacts/model_metrics.json"
    
    # Operational defaults
    DEFAULT_BUS_CAPACITY: int = 50
    TARGET_REGION: str = "WARANGAL"
    TARGET_LOCATION: str = "Warangal, Telangana, India"
    
    # Optional LLM integration
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
