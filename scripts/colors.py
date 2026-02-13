"""
Маппинг цветов в статусы процессов
"""
import logging
from typing import Dict, Optional

from models import BusinessProcess
from config import COLOR_STATUS_MAP, DEFAULT_STATUS

logger = logging.getLogger(__name__)


def normalize_color(color: str) -> str:
    """
    Нормализует цвет (lowercase, убирает пробелы)

    Args:
        color: HEX цвет (например, "#FFFFB5")

    Returns:
        Нормализованный цвет (например, "#ffffb5")
    """
    return color.lower().strip()


def map_color_to_status(color: Optional[str]) -> str:
    """
    Преобразует HEX цвет в статус процесса

    Args:
        color: HEX цвет (например, "#ffffb5") или None

    Returns:
        Статус процесса ("Описан", "Не описан", "В работе")
    """
    # Если цвета нет - дефолт
    if color is None:
        return DEFAULT_STATUS

    # Нормализация
    normalized = normalize_color(color)

    # Точное совпадение
    if normalized in COLOR_STATUS_MAP:
        return COLOR_STATUS_MAP[normalized]

    # Приближенное совпадение по RGB (для вариаций цветов)
    matched_status = fuzzy_match_color(normalized)
    if matched_status:
        return matched_status

    # Дефолт
    logger.warning(f"Unknown color: {color}, using default status '{DEFAULT_STATUS}'")
    return DEFAULT_STATUS


def fuzzy_match_color(color: str) -> Optional[str]:
    """
    Приближенное сопоставление цвета (по RGB значениям)

    Args:
        color: Нормализованный HEX цвет

    Returns:
        Статус процесса или None
    """
    if not color.startswith('#') or len(color) != 7:
        return None

    try:
        # Конвертация #RRGGBB в RGB
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)

        # Проверка на белый (близкий к #feffff)
        if r >= 250 and g >= 250 and b >= 250:
            return "Не описан"

        # Проверка на желтый (#ffffb5 или похожий)
        if r >= 240 and g >= 240 and b <= 200:
            return "Описан"

        # Проверка на оранжевый
        if r >= 240 and 130 <= g <= 180 and b <= 50:
            return "В работе"

    except ValueError:
        return None

    return None


def apply_colors(processes: Dict[str, BusinessProcess], color_map: Dict[str, str]):
    """
    Применяет цвета и статусы к процессам

    Args:
        processes: Словарь {process_id: BusinessProcess}
        color_map: Словарь {process_id: fill_color}
    """
    for process_id, process in processes.items():
        fill_color = color_map.get(process_id)
        process.fill_color = fill_color
        process.status = map_color_to_status(fill_color)

    # Статистика по статусам
    status_counts = {}
    for p in processes.values():
        status_counts[p.status] = status_counts.get(p.status, 0) + 1

    logger.info(f"Status distribution: {status_counts}")
