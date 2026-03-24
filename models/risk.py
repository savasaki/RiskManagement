"""
models/risk.py — ORM-модели (SQLAlchemy). 7 таблиц.
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import (Column, Integer, String, Text, DateTime,
                        CheckConstraint, ForeignKey, UniqueConstraint)
from sqlalchemy.orm import relationship
from database.connection import Base

# Часовой пояс Перми (GMT+5)
PERM_TZ = timezone(timedelta(hours=5))

def perm_now():
    """Текущее время в часовом поясе Перми (UTC+5)."""
    return datetime.now(PERM_TZ).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    role = Column(String(50), nullable=False, default="Сотрудник")
    created_at = Column(DateTime, nullable=False, default=perm_now)
    __table_args__ = (CheckConstraint("role IN ('Менеджер','Сотрудник')", name="ck_user_role"),)


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    status = Column(String(50), nullable=False, default="Активный")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=perm_now)
    creator = relationship("User", foreign_keys=[created_by])
    members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    risks = relationship("Risk", back_populates="project", cascade="all, delete-orphan")
    __table_args__ = (CheckConstraint("status IN ('Активный','Завершён','Приостановлен')", name="ck_proj_st"),)


class ProjectMember(Base):
    __tablename__ = "project_members"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    project = relationship("Project", back_populates="members")
    user = relationship("User")
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_proj_user"),)


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    status = Column(String(50), nullable=False, default="Новая")
    assigned_to = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=perm_now)
    project = relationship("Project", back_populates="tasks")
    assignee = relationship("User", foreign_keys=[assigned_to])
    risks = relationship("Risk", back_populates="task")
    __table_args__ = (CheckConstraint("status IN ('Новая','В работе','Завершена')", name="ck_task_st"),)


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, default="")
    risks = relationship("Risk", back_populates="category")


class Risk(Base):
    __tablename__ = "risks"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    probability = Column(Integer, nullable=False)
    impact = Column(Integer, nullable=False)
    risk_score = Column(Integer, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    response_strategy = Column(Text, default="")
    status = Column(String(50), nullable=False, default="Open")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=perm_now)
    project = relationship("Project", back_populates="risks")
    task = relationship("Task", back_populates="risks")
    category = relationship("Category", back_populates="risks")
    owner = relationship("User", foreign_keys=[owner_id])
    creator = relationship("User", foreign_keys=[created_by])
    history = relationship("RiskHistory", back_populates="risk", cascade="all, delete-orphan",
                           order_by="RiskHistory.changed_at.desc()")
    __table_args__ = (
        CheckConstraint("probability >= 1 AND probability <= 5", name="ck_prob"),
        CheckConstraint("impact >= 1 AND impact <= 5", name="ck_impact"),
        CheckConstraint("status IN ('Open','Mitigation','Closed')", name="ck_risk_st"),
    )


class RiskHistory(Base):
    __tablename__ = "risk_history"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    risk_id = Column(Integer, ForeignKey("risks.id", ondelete="CASCADE"), nullable=False, index=True)
    field_name = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    changed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    changed_at = Column(DateTime, nullable=False, default=perm_now)
    risk = relationship("Risk", back_populates="history")
    changer = relationship("User")
