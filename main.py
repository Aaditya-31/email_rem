import logging
import os
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from models.schemas import settings
from database.mongodb import db_manager
from routes.api_routes import router as api_router

# Setup Logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("App")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages application database startup and shutdown.
    """
    logger.info("Starting up Email Reminder AI Agent...")
    await db_manager.connect()
    yield
    logger.info("Shutting down Email Reminder AI Agent...")
    await db_manager.disconnect()

# Bootstrap FastAPI
app = FastAPI(
    title="Email Reminder AI Agent",
    description="Planner-Executor Pattern email priority reminder agent",
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS for simple dashboard sandbox testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Wire Routes
app.include_router(api_router)

# Mount Dashboard static folders
os.makedirs("static", exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    dashboard_path = os.path.join("static", "index.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    return HTMLResponse("<h2>Aether Email Agent: Dashboard loading... Please refresh.</h2>")

if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
