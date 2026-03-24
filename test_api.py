"""
test_api.py — Автоматические тесты REST API (расширенная версия).
"""
import json, urllib.request, urllib.error, sys

BASE = "http://localhost:8000/api/v1"
OK = 0; FAIL = 0

def req(method, path, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body else None
    r = urllib.request.Request(url, data=data, method=method)
    if data: r.add_header("Content-Type", "application/json")
    try:
        resp = urllib.request.urlopen(r)
        body_bytes = resp.read()
        if resp.status == 204 or not body_bytes: return resp.status, None
        ct = resp.headers.get("Content-Type", "")
        if "json" in ct: return resp.status, json.loads(body_bytes)
        return resp.status, body_bytes
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read())
        except: return e.code, None

def check(cond, msg):
    global OK, FAIL
    if cond: OK += 1; print(f"  ✓ {msg}")
    else: FAIL += 1; print(f"  ✗ FAIL: {msg}")

print("=" * 50)
print("  ТЕСТЫ REST API: Управление рисками v2.0")
print("=" * 50)
print()

# 1. Users
print("[1] GET /users/ — загрузка пользователей")
s, d = req("GET", "/users/")
check(s == 200, f"Статус {s}")
check(len(d) >= 5, f"Пользователей >= 5")
MANAGER = next((u for u in d if u["role"] == "Менеджер"), d[0])
EMPLOYEE = next((u for u in d if u["role"] == "Сотрудник"), d[1])
USER_ID = MANAGER["id"]
check("name" in d[0], "Поле name присутствует")
check("role" in d[0], "Поле role присутствует")
check(MANAGER["role"] == "Менеджер", f"Менеджер найден: {MANAGER['name']}")
check(EMPLOYEE["role"] == "Сотрудник", f"Сотрудник найден: {EMPLOYEE['name']}")
print()

# 2. Categories
print("[2] GET /categories/ — загрузка категорий")
s, d = req("GET", "/categories/")
check(s == 200, f"Статус {s}")
check(len(d) >= 5, f"Категорий >= 5")
CAT_ID = d[0]["id"]
print()

# 3. Projects
print("[3] GET /projects/ — загрузка проектов")
s, d = req("GET", f"/projects/?user_id={USER_ID}")
check(s == 200, f"Статус {s}")
check(len(d) >= 1, f"Проектов >= 1")
PROJ_ID = d[0]["id"]
print()

# 4. Create project
print("[4] POST /projects/ — создание проекта")
s, d = req("POST", f"/projects/?user_id={USER_ID}", {"name": "Тестовый проект", "description": "Для тестов"})
check(s == 201, f"Статус {s} (Created)")
TEST_PROJ = d["id"]
check(d["name"] == "Тестовый проект", "Название совпадает")
print()

# 5. Tasks
print("[5] POST /tasks/ — создание задачи")
s, d = req("POST", "/tasks/", {"project_id": TEST_PROJ, "title": "Тестовая задача", "status": "Новая"})
check(s == 201, f"Статус {s}")
TASK_ID = d["id"]
print()

# 6. GET tasks
print("[6] GET /tasks/ — задачи проекта")
s, d = req("GET", f"/tasks/?project_id={TEST_PROJ}")
check(s == 200, f"Статус {s}")
check(len(d) >= 1, "Задача найдена")
print()

# 7. Create risk
print("[7] POST /risks/ — создание риска")
s, d = req("POST", f"/risks/?user_id={USER_ID}", {
    "project_id": TEST_PROJ, "task_id": TASK_ID, "category_id": CAT_ID,
    "title": "Тестовый риск", "probability": 4, "impact": 5,
    "owner_id": USER_ID, "status": "Open"
})
check(s == 201, f"Статус {s}")
RISK_ID = d["id"]
check(d["risk_score"] == 20, f"risk_score = {d['risk_score']} (4×5=20)")
check(d["project_id"] == TEST_PROJ, "Привязан к проекту")
check(d["task_id"] == TASK_ID, "Привязан к задаче")
check(d["category_name"] != "", "Категория заполнена")
print()

# 8. GET risk by id
print(f"[8] GET /risks/{RISK_ID} — получение по ID")
s, d = req("GET", f"/risks/{RISK_ID}")
check(s == 200, f"Статус {s}")
check(d["id"] == RISK_ID, "ID совпадает")
print()

# 9. Update risk
print(f"[9] PUT /risks/{RISK_ID} — обновление")
s, d = req("PUT", f"/risks/{RISK_ID}?user_id={USER_ID}", {"probability": 2, "impact": 3, "status": "Mitigation"})
check(s == 200, f"Статус {s}")
check(d["risk_score"] == 6, f"risk_score пересчитан = {d['risk_score']} (2×3=6)")
check(d["status"] == "Mitigation", "Статус изменён")
print()

# 10. Filter by project
print("[10] GET /risks/?project_id= — фильтрация по проекту")
s, d = req("GET", f"/risks/?project_id={TEST_PROJ}")
check(s == 200, f"Статус {s}")
check(all(r["project_id"] == TEST_PROJ for r in d), "Все риски принадлежат проекту")
print()

# 11. Filter by status
print("[11] GET /risks/?status=Mitigation — фильтрация")
s, d = req("GET", f"/risks/?project_id={TEST_PROJ}&status=Mitigation")
check(s == 200, f"Статус {s}")
check(all(r["status"] == "Mitigation" for r in d), "Все = Mitigation")
print()

# 12. Validation - empty title
print("[12] POST /risks/ — валидация (пустое название)")
s, d = req("POST", f"/risks/?user_id={USER_ID}", {
    "project_id": TEST_PROJ, "title": "", "probability": 3, "impact": 3, "owner_id": USER_ID
})
check(s == 422, f"Статус {s} (Validation Error)")
print()

# 13. Validation - probability out of range
print("[13] POST /risks/ — валидация (probability=10)")
s, d = req("POST", f"/risks/?user_id={USER_ID}", {
    "project_id": TEST_PROJ, "title": "X", "probability": 10, "impact": 3, "owner_id": USER_ID
})
check(s == 422, f"Статус {s} (Validation Error)")
print()

# 14. History
print(f"[14] GET /risks/{RISK_ID}/history — история изменений")
s, d = req("GET", f"/risks/{RISK_ID}/history")
check(s == 200, f"Статус {s}")
check(len(d) >= 1, f"История не пуста ({len(d)} записей)")
check("field_name" in d[0] and "old_value" in d[0], "Структура записи корректна")
print()

# 15. Export
print("[15] GET /risks/export/csv — экспорт в Excel")
s, d = req("GET", f"/risks/export/csv?project_id={TEST_PROJ}")
check(s == 200, f"Статус {s}")
check(len(d) > 1000, f"Файл не пустой ({len(d)} байт)")
print()

# 16. Project members
print(f"[16] GET /projects/{TEST_PROJ}/members — участники")
s, d = req("GET", f"/projects/{TEST_PROJ}/members")
check(s == 200, f"Статус {s}")
check(len(d) >= 1, "Есть участники")
print()

# 17. Delete risk
print(f"[17] DELETE /risks/{RISK_ID} — удаление")
s, _ = req("DELETE", f"/risks/{RISK_ID}?user_id={USER_ID}")
check(s == 204, f"Статус {s} (No Content)")
s2, _ = req("GET", f"/risks/{RISK_ID}")
check(s2 == 404, f"GET после удаления → {s2}")
print()

# 18. Delete task
print(f"[18] DELETE /tasks/{TASK_ID} — удаление задачи")
s, _ = req("DELETE", f"/tasks/{TASK_ID}?user_id={USER_ID}")
check(s == 204, f"Статус {s}")
print()

# 19. Delete project
print(f"[19] DELETE /projects/{TEST_PROJ} — удаление проекта")
s, _ = req("DELETE", f"/projects/{TEST_PROJ}?user_id={USER_ID}")
check(s == 204, f"Статус {s}")
print()

# 20. 404
print("[20] GET /risks/99999 — несуществующий ID")
s, _ = req("GET", "/risks/99999")
check(s == 404, f"Статус {s}")
print()

# 21. Role check — employee cannot create project
print(f"[21] POST /projects/ — сотрудник не может создать проект")
s, d = req("POST", f"/projects/?user_id={EMPLOYEE['id']}", {"name": "Запрещённый проект"})
check(s == 403, f"Статус {s} (Forbidden)")
print()

# 22. Role check — employee cannot delete risk
print(f"[22] DELETE — сотрудник не может удалять")
s, _ = req("DELETE", f"/risks/1?user_id={EMPLOYEE['id']}")
check(s == 403, f"Статус {s} (Forbidden)")
print()

print("=" * 50)
total = OK + FAIL
print(f"  ИТОГО: {OK}/{total} тестов пройдено", end="  ")
if FAIL == 0: print("✓ ВСЕ ТЕСТЫ ПРОЙДЕНЫ")
else: print(f"✗ {FAIL} ПРОВАЛЕНО"); sys.exit(1)
print("=" * 50)
