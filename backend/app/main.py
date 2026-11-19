import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import settings
from backend.app.database import engine, Base, SessionLocal
from backend.app.routers import health, transit, occupancy, prediction, chat, notifications

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

app = FastAPI(
    title="AI Transportation System API",
    description="Intelligent Public Bus Occupancy, Seat Availability Forecasting & NLP Assistant for Warangal, Telangana",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for local development and frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(health.router)
app.include_router(transit.router)
app.include_router(occupancy.router)
app.include_router(prediction.router)
app.include_router(chat.router)
app.include_router(notifications.router)

@app.get("/")
def root():
    return {
        "project": "AI Transportation System",
        "location": "Warangal, Telangana, India",
        "status": "online",
        "documentation": "/docs",
        "api_health": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
