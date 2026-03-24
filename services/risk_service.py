"""
services/risk_service.py — Бизнес-логика всех сущностей.
"""
import io, logging
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from models.risk import User, Project, ProjectMember, Task, Category, Risk, RiskHistory, perm_now

logger = logging.getLogger("risk_management")
logger.setLevel(logging.INFO)
LOG_FMT = "[%(asctime)s] %(levelname)-8s %(message)s"
LOG_DATE = "%Y-%m-%d %H:%M:%S"

class PermFormatter(logging.Formatter):
    """Форматтер с пермским временем (UTC+5)."""
    def formatTime(self, record, datefmt=None):
        from models.risk import perm_now
        return perm_now().strftime(datefmt or LOG_DATE)

_fh = logging.FileHandler("risk_management.log", encoding="utf-8")
_fh.setFormatter(PermFormatter(LOG_FMT, datefmt=LOG_DATE))
logger.handlers = [_fh]
logger.propagate = False

def _log(msg):
    logger.info(msg)
    print(f"[{perm_now().strftime('%Y-%m-%d %H:%M:%S')}] INFO     {msg}", flush=True)

FIELD_RU = {"title":"название","description":"описание","probability":"вероятность",
    "impact":"влияние","risk_score":"уровень_риска","owner_id":"ответственный",
    "response_strategy":"стратегия","status":"статус","category_id":"категория",
    "task_id":"задача","project_id":"проект"}
STATUS_RU = {"Open":"Открыт","Mitigation":"В работе","Closed":"Закрыт"}

def calculate_risk_score(p, i): return p * i

def _risk_level_label(s):
    if s>=15: return "Критический"
    if s>=9: return "Высокий"
    if s>=4: return "Средний"
    return "Низкий"

def _risk_level_key(s):
    if s>=15: return "critical"
    if s>=9: return "high"
    if s>=4: return "medium"
    return "low"

# ══════════════════════════════════════
# USERS
# ══════════════════════════════════════
def create_user(db: Session, data):
    u = User(name=data.name, email=data.email, role=data.role.value if hasattr(data.role,'value') else data.role)
    db.add(u); db.commit(); db.refresh(u)
    _log(f"СОЗДАН пользователь #{u.id} «{u.name}» ({u.role})")
    return u

def get_users(db: Session):
    return db.query(User).order_by(User.name).all()

def get_user(db: Session, uid: int):
    return db.query(User).filter(User.id == uid).first()

def update_user(db: Session, uid: int, data):
    u = get_user(db, uid)
    if not u: return None
    for f, v in data.model_dump(exclude_unset=True).items():
        if f == "role" and v is not None:
            v = v.value if hasattr(v, "value") else v
        setattr(u, f, v)
    db.commit(); db.refresh(u)
    _log(f"ОБНОВЛЁН пользователь #{u.id} «{u.name}» ({u.role})")
    return u

def delete_user(db: Session, uid: int):
    u = get_user(db, uid)
    if not u: return False, None
    # Проверка RESTRICT: нельзя удалить если есть риски
    risk_count = db.query(Risk).filter((Risk.owner_id == uid) | (Risk.created_by == uid)).count()
    if risk_count > 0:
        return False, f"Нельзя удалить: пользователь является ответственным или автором {risk_count} рисков"
    proj_count = db.query(Project).filter(Project.created_by == uid).count()
    if proj_count > 0:
        return False, f"Нельзя удалить: пользователь является создателем {proj_count} проектов"
    # Удаляем участие в проектах
    db.query(ProjectMember).filter(ProjectMember.user_id == uid).delete()
    _log(f"УДАЛЁН пользователь #{u.id} «{u.name}»")
    db.delete(u); db.commit()
    return True, None

# ══════════════════════════════════════
# CATEGORIES
# ══════════════════════════════════════
def get_categories(db: Session):
    return db.query(Category).order_by(Category.name).all()

def create_category(db: Session, data):
    c = Category(name=data.name, description=data.description)
    db.add(c); db.commit(); db.refresh(c)
    _log(f"СОЗДАНА категория #{c.id} «{c.name}»")
    return c

# ══════════════════════════════════════
# PROJECTS
# ══════════════════════════════════════
def create_project(db: Session, data, user_id: int):
    status_val = data.status.value if hasattr(data.status, 'value') else data.status
    p = Project(name=data.name, description=data.description, status=status_val, created_by=user_id)
    db.add(p); db.commit(); db.refresh(p)
    db.add(ProjectMember(project_id=p.id, user_id=user_id))
    db.commit()
    _log(f"СОЗДАН проект #{p.id} «{p.name}»")
    return p

def get_projects(db: Session, user_id: int = None):
    q = db.query(Project)
    if user_id:
        q = q.join(ProjectMember).filter(ProjectMember.user_id == user_id)
    return q.order_by(Project.created_at.desc()).all()

def get_project(db: Session, pid: int):
    return db.query(Project).filter(Project.id == pid).first()

def update_project(db: Session, pid: int, data):
    p = get_project(db, pid)
    if not p: return None
    for f, v in data.model_dump(exclude_unset=True).items():
        if f == "status" and v is not None:
            v = v.value if hasattr(v, "value") else v
        setattr(p, f, v)
    db.commit(); db.refresh(p)
    _log(f"ОБНОВЛЁН проект #{p.id} «{p.name}»")
    return p

def delete_project(db: Session, pid: int):
    p = get_project(db, pid)
    if not p: return False
    _log(f"УДАЛЁН проект #{p.id} «{p.name}»")
    db.delete(p); db.commit()
    return True

def get_project_members(db: Session, pid: int):
    return db.query(ProjectMember).filter(ProjectMember.project_id == pid).all()

def add_project_member(db: Session, pid: int, uid: int):
    existing = db.query(ProjectMember).filter(ProjectMember.project_id==pid, ProjectMember.user_id==uid).first()
    if existing: return existing
    m = ProjectMember(project_id=pid, user_id=uid)
    db.add(m); db.commit(); db.refresh(m)
    u = db.query(User).filter(User.id==uid).first()
    p = db.query(Project).filter(Project.id==pid).first()
    _log(f"ДОБАВЛЕН участник «{u.name if u else uid}» в проект «{p.name if p else pid}»")
    return m

def remove_project_member(db: Session, pid: int, uid: int):
    m = db.query(ProjectMember).filter(ProjectMember.project_id==pid, ProjectMember.user_id==uid).first()
    if m:
        u = db.query(User).filter(User.id==uid).first()
        p = db.query(Project).filter(Project.id==pid).first()
        _log(f"УДАЛЁН участник «{u.name if u else uid}» из проекта «{p.name if p else pid}»")
        db.delete(m); db.commit(); return True
    return False

# ══════════════════════════════════════
# TASKS
# ══════════════════════════════════════
def create_task(db: Session, data):
    status_val = data.status.value if hasattr(data.status, 'value') else data.status
    t = Task(project_id=data.project_id, title=data.title, description=data.description,
             status=status_val, assigned_to=data.assigned_to)
    db.add(t); db.commit(); db.refresh(t)
    _log(f"СОЗДАНА задача #{t.id} «{t.title}» в проекте #{t.project_id}")
    return t

def get_tasks(db: Session, project_id: int):
    return db.query(Task).filter(Task.project_id == project_id).order_by(Task.created_at.desc()).all()

def get_task(db: Session, tid: int):
    return db.query(Task).filter(Task.id == tid).first()

def update_task(db: Session, tid: int, data):
    t = get_task(db, tid)
    if not t: return None
    for f, v in data.model_dump(exclude_unset=True).items():
        if f == "status" and v is not None:
            v = v.value if hasattr(v, "value") else v
        setattr(t, f, v)
    db.commit(); db.refresh(t)
    _log(f"ОБНОВЛЕНА задача #{t.id} «{t.title}»")
    return t

def delete_task(db: Session, tid: int):
    t = get_task(db, tid)
    if not t: return False
    _log(f"УДАЛЕНА задача #{t.id} «{t.title}»")
    db.delete(t); db.commit()
    return True

# ══════════════════════════════════════
# RISKS
# ══════════════════════════════════════
def create_risk(db: Session, data, user_id: int):
    score = calculate_risk_score(data.probability, data.impact)
    status_val = data.status.value if hasattr(data.status, 'value') else data.status
    r = Risk(project_id=data.project_id, task_id=data.task_id, category_id=data.category_id,
             title=data.title, description=data.description, probability=data.probability,
             impact=data.impact, risk_score=score, owner_id=data.owner_id,
             response_strategy=data.response_strategy, status=status_val, created_by=user_id)
    db.add(r); db.commit(); db.refresh(r)
    _log(f"СОЗДАН риск #{r.id} «{r.title}» | score={r.risk_score} | проект #{r.project_id}")
    return r

def get_risk_by_id(db: Session, rid: int):
    return db.query(Risk).filter(Risk.id == rid).first()

def get_all_risks(db: Session, *, project_id: int = None, status: str = None,
                  min_score: int = None, max_score: int = None,
                  sort_by: str = "risk_score", sort_order: str = "desc"):
    q = db.query(Risk)
    if project_id: q = q.filter(Risk.project_id == project_id)
    if status: q = q.filter(Risk.status == status)
    if min_score: q = q.filter(Risk.risk_score >= min_score)
    if max_score: q = q.filter(Risk.risk_score <= max_score)
    cols = {"risk_score":Risk.risk_score,"probability":Risk.probability,"impact":Risk.impact,
            "created_at":Risk.created_at,"title":Risk.title,"status":Risk.status}
    col = cols.get(sort_by, Risk.risk_score)
    q = q.order_by(desc(col) if sort_order=="desc" else asc(col))
    return q.all()

def update_risk(db: Session, rid: int, data, user_id: int = None):
    r = get_risk_by_id(db, rid)
    if not r: return None
    update_data = data.model_dump(exclude_unset=True)
    changed = []
    for f, v in update_data.items():
        if f == "status" and v is not None:
            v = v.value if hasattr(v, "value") else v
        old = getattr(r, f)
        if str(old) != str(v):
            _record_change(db, rid, f, old, v, user_id)
            disp_old = STATUS_RU.get(old, old) if f == "status" else old
            disp_new = STATUS_RU.get(v, v) if f == "status" else v
            changed.append(f"{FIELD_RU.get(f,f)}: {disp_old} → {disp_new}")
        setattr(r, f, v)
    new_score = calculate_risk_score(r.probability, r.impact)
    if r.risk_score != new_score:
        _record_change(db, rid, "risk_score", r.risk_score, new_score, user_id)
        changed.append(f"уровень_риска: {r.risk_score} → {new_score}")
        r.risk_score = new_score
    db.commit(); db.refresh(r)
    if changed:
        _log(f"ОБНОВЛЁН риск #{r.id} «{r.title}» | изменения: {'; '.join(changed)}")
    return r

def delete_risk(db: Session, rid: int):
    r = get_risk_by_id(db, rid)
    if not r: return False
    _log(f"УДАЛЁН риск #{r.id} «{r.title}»")
    db.delete(r); db.commit()
    return True

def get_risk_history(db: Session, rid: int):
    return db.query(RiskHistory).filter(RiskHistory.risk_id == rid)\
        .order_by(RiskHistory.changed_at.desc()).all()

def _record_change(db, rid, field, old, new, user_id=None):
    db.add(RiskHistory(risk_id=rid, field_name=field,
                       old_value=str(old) if old is not None else None,
                       new_value=str(new) if new is not None else None,
                       changed_by=user_id))

# ══════════════════════════════════════
# EXPORT XLSX
# ══════════════════════════════════════
def export_risks_xlsx(db: Session, *, project_id=None, status=None, level=None,
                      category_id=None, search=None, sort_by="risk_score", sort_order="desc"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    q = db.query(Risk)
    if project_id: q = q.filter(Risk.project_id == project_id)
    if status: q = q.filter(Risk.status == status)
    if category_id: q = q.filter(Risk.category_id == category_id)
    if search: q = q.filter((Risk.title.ilike(f"%{search}%")))
    cols = {"risk_score":Risk.risk_score,"created_at":Risk.created_at,"title":Risk.title}
    col = cols.get(sort_by, Risk.risk_score)
    q = q.order_by(desc(col) if sort_order=="desc" else asc(col))
    risks = q.all()
    if level:
        risks = [r for r in risks if _risk_level_key(r.risk_score) == level]

    # Preload names
    users = {u.id: u.name for u in db.query(User).all()}
    cats = {c.id: c.name for c in db.query(Category).all()}
    projs = {p.id: p.name for p in db.query(Project).all()}
    tsks = {t.id: t.title for t in db.query(Task).all()}

    wb = Workbook(); ws = wb.active; ws.title = "Реестр рисков"
    hf = Font(bold=True, color="FFFFFF", size=11)
    hfill = PatternFill(start_color="3B4CC0", end_color="3B4CC0", fill_type="solid")
    ha = Alignment(horizontal="center", vertical="center", wrap_text=True)
    brd = Border(left=Side(style="thin",color="D0D0D0"),right=Side(style="thin",color="D0D0D0"),
                 top=Side(style="thin",color="D0D0D0"),bottom=Side(style="thin",color="D0D0D0"))
    ca = Alignment(horizontal="center",vertical="center")

    lf = {"Низкий":PatternFill(start_color="D5F5E3",end_color="D5F5E3",fill_type="solid"),
          "Средний":PatternFill(start_color="FEF9E7",end_color="FEF9E7",fill_type="solid"),
          "Высокий":PatternFill(start_color="FDEDEC",end_color="FDEDEC",fill_type="solid"),
          "Критический":PatternFill(start_color="F1948A",end_color="F1948A",fill_type="solid")}
    lt = {"Низкий":Font(color="1E8449",bold=True),"Средний":Font(color="B7950B",bold=True),
          "Высокий":Font(color="E67E22",bold=True),"Критический":Font(color="C0392B",bold=True)}

    headers = ["ID","Проект","Задача","Категория","Название","Описание","Вер.\n(1-5)",
               "Вл.\n(1-5)","Уровень\nриска","Уровень","Ответственный",
               "Стратегия","Статус","Дата"]
    for c,t in enumerate(headers,1):
        cell=ws.cell(row=1,column=c,value=t); cell.font=hf; cell.fill=hfill; cell.alignment=ha; cell.border=brd
    ws.row_dimensions[1].height = 36

    for ri,r in enumerate(risks,2):
        lvl = _risk_level_label(r.risk_score)
        vals = [r.id, projs.get(r.project_id,""), tsks.get(r.task_id,"") if r.task_id else "", cats.get(r.category_id,""),
                r.title, r.description or "", r.probability, r.impact, r.risk_score,
                lvl, users.get(r.owner_id,""), r.response_strategy or "",
                STATUS_RU.get(r.status,r.status),
                r.created_at.strftime("%d.%m.%Y %H:%M") if r.created_at else ""]
        for c,v in enumerate(vals,1):
            cell=ws.cell(row=ri,column=c,value=v); cell.border=brd
            if c in (1,7,8,9,13,14): cell.alignment=ca
            if c in (9,10): cell.fill=lf.get(lvl,PatternFill()); cell.font=lt.get(lvl,Font())

    widths=[6,20,20,16,30,40,8,8,10,14,18,40,12,16]
    for i,w in enumerate(widths,1): ws.column_dimensions[ws.cell(row=1,column=i).column_letter].width=w
    ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions

    out=io.BytesIO(); wb.save(out); out.seek(0)
    _log(f"ЭКСПОРТ XLSX | {len(risks)} рисков выгружено")
    return out.getvalue()
