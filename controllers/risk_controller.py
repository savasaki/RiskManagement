"""
controllers/risk_controller.py — REST API для всех сущностей.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from fastapi.responses import Response
from sqlalchemy.orm import Session
from database.connection import get_db
from models.schemas import (UserCreate, UserUpdate, UserResponse, CategoryCreate, CategoryResponse,
    ProjectCreate, ProjectUpdate, ProjectResponse, ProjectMemberAdd, ProjectMemberResponse,
    TaskCreate, TaskUpdate, TaskResponse,
    RiskCreate, RiskUpdate, RiskResponse, RiskHistoryResponse)
from services import risk_service

router = APIRouter(prefix="/risks", tags=["Risks"])
users_router = APIRouter(prefix="/users", tags=["Users"])
projects_router = APIRouter(prefix="/projects", tags=["Projects"])
tasks_router = APIRouter(prefix="/tasks", tags=["Tasks"])
categories_router = APIRouter(prefix="/categories", tags=["Categories"])

def _require_manager(db: Session, user_id: Optional[int]):
    """Проверка что пользователь — Менеджер. Сотрудник получит 403."""
    if not user_id:
        raise HTTPException(403, "Требуется указать user_id")
    user = risk_service.get_user(db, user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    if user.role != "Менеджер":
        raise HTTPException(403, "Недостаточно прав. Требуется роль: Менеджер")
    return user

def _uid(x_user_id: Optional[int] = Header(None)) -> Optional[int]:
    return x_user_id

@users_router.get("/", response_model=List[UserResponse])
def list_users(db: Session = Depends(get_db)):
    return risk_service.get_users(db)

@users_router.post("/", response_model=UserResponse, status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    return risk_service.create_user(db, data)

@users_router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    u = risk_service.get_user(db, user_id)
    if not u: raise HTTPException(404, "Пользователь не найден")
    return u

@users_router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, data: UserUpdate, manager_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, manager_id)
    u = risk_service.update_user(db, user_id, data)
    if not u: raise HTTPException(404, "Пользователь не найден")
    return u

@users_router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, manager_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, manager_id)
    ok, err = risk_service.delete_user(db, user_id)
    if err: raise HTTPException(409, err)
    if not ok: raise HTTPException(404, "Пользователь не найден")

@categories_router.get("/", response_model=List[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return risk_service.get_categories(db)

@categories_router.post("/", response_model=CategoryResponse, status_code=201)
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    return risk_service.create_category(db, data)

@projects_router.get("/", response_model=List[dict])
def list_projects(user_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    projs = risk_service.get_projects(db, user_id)
    result = []
    for p in projs:
        result.append({"id":p.id,"name":p.name,"description":p.description,"status":p.status,
            "created_by":p.created_by,"created_at":p.created_at.isoformat() if p.created_at else "",
            "creator_name":p.creator.name if p.creator else "",
            "member_count":len(p.members),"task_count":len(p.tasks),"risk_count":len(p.risks)})
    return result

@projects_router.post("/", status_code=201)
def create_project(data: ProjectCreate, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    p = risk_service.create_project(db, data, user_id)
    return {"id":p.id,"name":p.name,"status":p.status}

@projects_router.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    p = risk_service.get_project(db, project_id)
    if not p: raise HTTPException(404)
    return {"id":p.id,"name":p.name,"description":p.description,"status":p.status,
            "created_by":p.created_by,"created_at":p.created_at.isoformat() if p.created_at else "",
            "creator_name":p.creator.name if p.creator else "",
            "member_count":len(p.members),"task_count":len(p.tasks),"risk_count":len(p.risks)}

@projects_router.put("/{project_id}")
def update_project(project_id: int, data: ProjectUpdate, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    p = risk_service.update_project(db, project_id, data)
    if not p: raise HTTPException(404)
    return {"id":p.id,"name":p.name,"status":p.status}

@projects_router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    if not risk_service.delete_project(db, project_id): raise HTTPException(404)

# Project members
@projects_router.get("/{project_id}/members", response_model=List[dict])
def list_members(project_id: int, db: Session = Depends(get_db)):
    members = risk_service.get_project_members(db, project_id)
    return [{"id":m.id,"project_id":m.project_id,"user_id":m.user_id,
             "user_name":m.user.name if m.user else "","user_role":m.user.role if m.user else ""} for m in members]

@projects_router.post("/{project_id}/members", status_code=201)
def add_member(project_id: int, data: ProjectMemberAdd, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    m = risk_service.add_project_member(db, project_id, data.user_id)
    return {"id":m.id,"user_id":m.user_id}

@projects_router.delete("/{project_id}/members/{user_id}", status_code=204)
def remove_member(project_id: int, user_id: int, current_user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, current_user_id)
    risk_service.remove_project_member(db, project_id, user_id)

@tasks_router.get("/", response_model=List[dict])
def list_tasks(project_id: int = Query(...), db: Session = Depends(get_db)):
    tasks = risk_service.get_tasks(db, project_id)
    return [{"id":t.id,"project_id":t.project_id,"title":t.title,"description":t.description,
             "status":t.status,"assigned_to":t.assigned_to,"created_at":t.created_at.isoformat() if t.created_at else "",
             "assignee_name":t.assignee.name if t.assignee else ""} for t in tasks]

@tasks_router.post("/", status_code=201)
def create_task(data: TaskCreate, db: Session = Depends(get_db)):
    t = risk_service.create_task(db, data)
    return {"id":t.id,"title":t.title,"project_id":t.project_id}

@tasks_router.get("/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db)):
    t = risk_service.get_task(db, task_id)
    if not t: raise HTTPException(404)
    return {"id":t.id,"project_id":t.project_id,"title":t.title,"description":t.description,
            "status":t.status,"assigned_to":t.assigned_to,"created_at":t.created_at.isoformat() if t.created_at else "",
            "assignee_name":t.assignee.name if t.assignee else ""}

@tasks_router.put("/{task_id}")
def update_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db)):
    t = risk_service.update_task(db, task_id, data)
    if not t: raise HTTPException(404)
    return {"id":t.id,"title":t.title,"status":t.status}

@tasks_router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    if not risk_service.delete_task(db, task_id): raise HTTPException(404)

@router.post("/", status_code=201)
def create_risk(data: RiskCreate, user_id: int = Query(...), db: Session = Depends(get_db)):
    r = risk_service.create_risk(db, data, user_id)
    return _risk_dict(r, db)

@router.get("/")
def list_risks(project_id: Optional[int] = Query(None), status: Optional[str] = Query(None),
               min_score: Optional[int] = Query(None), max_score: Optional[int] = Query(None),
               sort_by: str = Query("risk_score"), sort_order: str = Query("desc"),
               db: Session = Depends(get_db)):
    risks = risk_service.get_all_risks(db, project_id=project_id, status=status,
                                        min_score=min_score, max_score=max_score,
                                        sort_by=sort_by, sort_order=sort_order)
    return [_risk_dict(r, db) for r in risks]

@router.get("/export/csv")
def export_xlsx(project_id: Optional[int] = Query(None), status: Optional[str] = Query(None),
                level: Optional[str] = Query(None), category_id: Optional[int] = Query(None),
                search: Optional[str] = Query(None),
                sort_by: str = Query("risk_score"), sort_order: str = Query("desc"),
                db: Session = Depends(get_db)):
    data = risk_service.export_risks_xlsx(db, project_id=project_id, status=status,
                                           level=level, category_id=category_id,
                                           search=search, sort_by=sort_by, sort_order=sort_order)
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition":"attachment; filename=risk_register.xlsx"})

@router.get("/{risk_id}")
def get_risk(risk_id: int, db: Session = Depends(get_db)):
    r = risk_service.get_risk_by_id(db, risk_id)
    if not r: raise HTTPException(404, "Риск не найден")
    return _risk_dict(r, db)

@router.put("/{risk_id}")
def update_risk(risk_id: int, data: RiskUpdate, user_id: Optional[int] = Query(None),
                db: Session = Depends(get_db)):
    r = risk_service.update_risk(db, risk_id, data, user_id)
    if not r: raise HTTPException(404, "Риск не найден")
    return _risk_dict(r, db)

@router.delete("/{risk_id}", status_code=204)
def delete_risk(risk_id: int, user_id: int = Query(...), db: Session = Depends(get_db)):
    _require_manager(db, user_id)
    if not risk_service.delete_risk(db, risk_id): raise HTTPException(404)

@router.get("/{risk_id}/history", response_model=List[dict])
def risk_history(risk_id: int, db: Session = Depends(get_db)):
    r = risk_service.get_risk_by_id(db, risk_id)
    if not r: raise HTTPException(404)
    hist = risk_service.get_risk_history(db, risk_id)
    return [{"id":h.id,"risk_id":h.risk_id,"field_name":h.field_name,
             "old_value":h.old_value,"new_value":h.new_value,
             "changed_by":h.changed_by,"changed_at":h.changed_at.isoformat() if h.changed_at else "",
             "changer_name":h.changer.name if h.changer else ""} for h in hist]

def _risk_dict(r, db):
    return {"id":r.id,"project_id":r.project_id,"task_id":r.task_id,"category_id":r.category_id,
            "title":r.title,"description":r.description,"probability":r.probability,"impact":r.impact,
            "risk_score":r.risk_score,"owner_id":r.owner_id,"response_strategy":r.response_strategy,
            "status":r.status,"created_by":r.created_by,
            "created_at":r.created_at.isoformat() if r.created_at else "",
            "owner_name":r.owner.name if r.owner else "",
            "category_name":r.category.name if r.category else "",
            "task_title":r.task.title if r.task else "",
            "project_name":r.project.name if r.project else ""}
