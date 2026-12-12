DAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб"]

DATA_FILE = "schedule.json"
SETTINGS_FILE = "settings.json"
REPORT_FILE = "report.txt"

DAY_START = 8.0
DAY_END = 20.0
MIN_WINDOW = 1.5

TYPE_WEIGHTS = {"lecture": 1.0, "seminar": 1.25, "self": 0.7}
TYPE_LABELS = {"lecture": "Лекция", "seminar": "Семинар", "self": "Сам. работа"}

COMPLEXITY_WEIGHTS = {"low": 0.9, "mid": 1.0, "high": 1.25}
COMPLEXITY_LABELS = {"low": "Низкая", "mid": "Средняя", "high": "Высокая"}

#недельные нормы санпин 1.2.3685-20 для студентов — 36 ч
NORM_PROFILES = {
    "school_57":   {"label": "Школьник 5–7 кл.",   "max_daily": 5.0, "max_weekly": 29},
    "school_89":   {"label": "Школьник 8–9 кл.",   "max_daily": 5.5, "max_weekly": 32},
    "school_1011": {"label": "Школьник 10–11 кл.", "max_daily": 5.5, "max_weekly": 34},
    "spo":         {"label": "Студент колледжа",   "max_daily": 6.0, "max_weekly": 36},
    "uni":         {"label": "Студент вуза",       "max_daily": 6.0, "max_weekly": 36},
}
DEFAULT_PROFILE = "uni"
