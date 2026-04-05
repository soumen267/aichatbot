import asyncio
import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.chat_routes import router as chat_router
from app.core.config import APP_ENV, APP_NAME, CORS_ALLOW_ORIGINS
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)
app = FastAPI(title=APP_NAME)


@app.on_event("startup")
async def startup_event():
    logger.info("Initializing sticky.io RAG System")
    logger.info("Application ready: name=%s env=%s", APP_NAME, APP_ENV)


@app.get("/")
async def home():
    return FileResponse("frontend/index.html")


app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
