from datetime import datetime

from database.connection import SessionLocal
from models.risk import Risk
from services.risk_service import calculate_risk_score


# Тестовые данные — типовые риски программного проекта
SAMPLE_RISKS = [
    {
        "title": "Уход ключевого разработчика",
        "description": (
            "Один из ведущих разработчиков может покинуть проект, "
            "что приведёт к потере экспертизы и задержке сроков."
        ),
        "probability": 3,
        "impact": 5,
        "owner": "Иванов А.С.",
        "response_strategy": "Документирование знаний, cross-training, парное программирование.",
        "status": "Open",
    },
    {
        "title": "Изменение требований заказчика",
        "description": (
            "Заказчик может существенно изменить ТЗ на поздних этапах разработки."
        ),
        "probability": 4,
        "impact": 4,
        "owner": "Петрова М.В.",
        "response_strategy": "Agile-итерации, частые демо, формализация change-request процесса.",
        "status": "Mitigation",
    },
    {
        "title": "Нарушение сроков поставки",
        "description": (
            "Задержка релиза из-за недооценки трудоёмкости задач."
        ),
        "probability": 4,
        "impact": 3,
        "owner": "Сидоров К.Н.",
        "response_strategy": "Буферное время в плане, декомпозиция задач, story points.",
        "status": "Open",
    },
    {
        "title": "Уязвимость в безопасности",
        "description": (
            "Обнаружение критической уязвимости в зависимостях проекта."
        ),
        "probability": 2,
        "impact": 5,
        "owner": "Козлов Д.А.",
        "response_strategy": "Регулярный аудит зависимостей, SAST/DAST-сканирование, bug bounty.",
        "status": "Open",
    },
    {
        "title": "Проблемы интеграции с внешней системой",
        "description": (
            "API партнёрского сервиса может измениться или стать недоступным."
        ),
        "probability": 3,
        "impact": 3,
        "owner": "Новикова Е.Л.",
        "response_strategy": "Мок-сервер, контрактное тестирование, fallback-механизмы.",
        "status": "Mitigation",
    },
    {
        "title": "Недостаточное тестовое покрытие",
        "description": (
            "Низкое покрытие кода тестами увеличивает риск регрессий."
        ),
        "probability": 3,
        "impact": 4,
        "owner": "Петрова М.В.",
        "response_strategy": "Установить порог покрытия ≥ 80 %, CI-проверка при каждом PR.",
        "status": "Open",
    },
    {
        "title": "Превышение бюджета",
        "description": (
            "Стоимость разработки может превысить запланированный бюджет."
        ),
        "probability": 2,
        "impact": 4,
        "owner": "Иванов А.С.",
        "response_strategy": "Еженедельный контроль burn-rate, приоритизация фич по ROI.",
        "status": "Closed",
    },
]


def seed_database() -> None:
    db = SessionLocal()
    try:
        existing_count = db.query(Risk).count()
        if existing_count > 0:
            return

        for item in SAMPLE_RISKS:
            risk = Risk(
                title=item["title"],
                description=item["description"],
                probability=item["probability"],
                impact=item["impact"],
                risk_score=calculate_risk_score(item["probability"], item["impact"]),
                owner=item["owner"],
                response_strategy=item["response_strategy"],
                status=item["status"],
                created_at=datetime.utcnow(),
            )
            db.add(risk)

        db.commit()
        print(f"[seed] Добавлено {len(SAMPLE_RISKS)} тестовых рисков.")
    finally:
        db.close()
