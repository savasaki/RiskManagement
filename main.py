"""
main.py — Точка входа приложения FastAPI.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from database.connection import engine, Base
from database.seed import seed_database
from controllers.risk_controller import router, users_router, projects_router, tasks_router, categories_router

app = FastAPI(title="Risk Management System", version="2.0.0",
    description="REST API для управления рисками программных проектов с поддержкой проектов, задач, категорий и ролей.")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    seed_database()

app.include_router(users_router, prefix="/api/v1")
app.include_router(categories_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(router, prefix="/api/v1")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

@app.get("/", tags=["Frontend"])
def serve_frontend():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
