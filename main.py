"""
main.py — точка входа FastAPI.
Запуск локально:  uvicorn main:app --reload
Документация: http://127.0.0.1:8000/docs
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.seed import seed_database
from app.routers import notes, compose, cost, forecast, unit_economics


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database()  # создаёт таблицы и заливает начальные данные при первом старте
    yield


app = FastAPI(
    title="AromaBusiness Lab API",
    description="Оценка парфюмерных композиций, себестоимость и прогноз продаж",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: allow_origins=["*"] несовместим с allow_credentials=True —
# браузер отклонит такой ответ. Для публичного API credentials не нужен.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(notes.router, prefix="/api")
app.include_router(compose.router, prefix="/api")
app.include_router(cost.router, prefix="/api")
app.include_router(forecast.router, prefix="/api")
app.include_router(unit_economics.router, prefix="/api")


STATIC_DIR = Path(__file__).resolve().parent / "app" / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)  # иначе StaticFiles упадёт, если каталога нет


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/demo", include_in_schema=False)
def api_demo():
    """Демо-страница обращений к API (предыдущий интерфейс)."""
    return FileResponse(STATIC_DIR / "api-demo.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
