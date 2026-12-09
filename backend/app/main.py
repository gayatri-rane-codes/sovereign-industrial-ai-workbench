import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import configure_logging
from app.services.simulator_runner import advance

logger = logging.getLogger(__name__)
configure_logging()


async def _autorun_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(
                stop_event.wait(),
                timeout=max(0.1, settings.SIMULATOR_AUTORUN_INTERVAL_SECONDS),
            )
            break
        except asyncio.TimeoutError:
            db = SessionLocal()
            try:
                advance(db, 1)
                db.commit()
            except Exception as exc:
                db.rollback()
                logger.warning("Simulator autorun tick failed: %s", exc)
            finally:
                db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    stop_event = asyncio.Event()
    task: asyncio.Task[None] | None = None
    if settings.SIMULATOR_AUTORUN:
        task = asyncio.create_task(_autorun_loop(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        if task is not None:
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(title="Sovereign Industrial AI Workbench", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)
