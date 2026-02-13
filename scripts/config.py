"""
Конфигурация для экспорта бизнес-процессов ArchiMate
"""
import os
from pathlib import Path

# Пути к директориям
BASE_DIR = Path("/Users/leani/Documents/Работа (iCover)/Archi_export")
MODEL_DIR = BASE_DIR / "iCover_EA" / "model"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"

# Создание директорий
OUTPUT_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# XML пути
BUSINESS_DIR = MODEL_DIR / "business"
RELATIONS_DIR = MODEL_DIR / "relations"
DIAGRAMS_DIR = MODEL_DIR / "diagrams"

# Маппинг цветов в статусы (HEX код -> Статус)
COLOR_STATUS_MAP = {
    None: "Описан",              # Нет цвета - дефолт для бизнес-слоя
    "#ffffb5": "Описан",         # Светло-желтый (ArchiMate дефолт)
    "#feffff": "Не описан",      # Белый
    "#ffffff": "Не описан",      # Белый (альтернатива)
    "#ffa500": "В работе",       # Оранжевый
    "#ff8c00": "В работе",       # Темно-оранжевый (альтернатива)
}

DEFAULT_STATUS = "Описан"  # Дефолтный статус

# Excel настройки
EXCEL_FILE_NAME = "reestr_processov.xlsx"
EXCEL_SHEET_NAME = "Реестр процессов"

EXCEL_COLUMNS = [
    "Название процесса",
    "Группа процесса",
    "Владелец процесса",
    "Критичность",
    "Зрелость",
    "Автоматизация",
    "Статус",
    "Уровень процесса",
    "Ссылка на BPMN",
    "Ссылка на excel"
]

# Приоритетная диаграмма для цветов и групп
MASTER_DIAGRAM_NAME = "ВУ_Карта БП"

# Логирование
LOG_FILE = LOGS_DIR / "archi_export.log"
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
