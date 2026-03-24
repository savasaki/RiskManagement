"""
database/connection.py
Настройка подключения к SQLite через SQLAlchemy.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Путь к файлу базы данных SQLite
DATABASE_URL = "sqlite:///./risk_management.db"

# Создание движка SQLAlchemy
# check_same_thread=False необходим для SQLite при работе с FastAPI
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

# Фабрика сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()


def get_db():
    """
    Генератор сессии базы данных.
    Используется как зависимость (Depends) в маршрутах FastAPI.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
