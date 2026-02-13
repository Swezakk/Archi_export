#!/usr/bin/env python3
"""
Экспорт реестра бизнес-процессов из ArchiMate XML в Excel

Использование:
    python main.py
    python main.py --input ../iCover_EA/model --output ../output/custom_name.xlsx
"""
import argparse
import logging
import sys
from pathlib import Path

from config import MODEL_DIR, OUTPUT_DIR, EXCEL_FILE_NAME, LOG_FILE, LOG_LEVEL
from parsers import parse_processes, parse_relations, parse_diagrams
from hierarchy import build_hierarchy, calculate_levels, assign_groups, detect_cycles, break_cycles
from colors import apply_colors
from excel_export import export_to_excel


def setup_logging(log_level: str):
    """Настройка логирования"""
    numeric_level = getattr(logging, log_level.upper(), None)

    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO

    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def main():
    """Главная функция"""
    # Парсинг аргументов
    parser = argparse.ArgumentParser(description='Export ArchiMate processes to Excel')
    parser.add_argument('--input', default=str(MODEL_DIR), help='Path to model directory')
    parser.add_argument('--output', default=str(OUTPUT_DIR / EXCEL_FILE_NAME), help='Path to output Excel file')
    parser.add_argument('--log-level', default=LOG_LEVEL, choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Logging level')
    args = parser.parse_args()

    # Настройка логирования
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    try:
        logger.info("=" * 80)
        logger.info("Starting ArchiMate Business Process Export")
        logger.info(f"Input: {args.input}")
        logger.info(f"Output: {args.output}")
        logger.info("=" * 80)

        # Шаг 1: Парсинг процессов
        logger.info("Step 1: Parsing business processes...")
        processes = parse_processes(args.input)

        if len(processes) == 0:
            logger.error("No business processes found. Check input directory.")
            return 1

        logger.info(f"Loaded {len(processes)} processes")

        # Шаг 2: Парсинг связей
        logger.info("Step 2: Parsing relations...")
        relations = parse_relations(args.input)
        logger.info(f"Loaded {len(relations)} relations")

        # Шаг 3: Построение иерархии
        logger.info("Step 3: Building hierarchy...")
        root_processes = build_hierarchy(processes, relations)

        # Обнаружение и разрыв циклов
        cycles = detect_cycles(processes)
        if cycles:
            logger.warning(f"Detected {len(cycles)} cycles, breaking them")
            break_cycles(processes, cycles)

        # Вычисление уровней
        calculate_levels(processes, root_processes)

        # Шаг 4: Парсинг диаграмм (цвета + визуальные группы)
        logger.info("Step 4: Parsing diagrams (colors and visual groups)...")
        color_map, visual_groups = parse_diagrams(args.input)
        logger.info(f"Found colors for {len(color_map)} processes")
        logger.info(f"Found visual groups for {len(visual_groups)} processes")

        # Определение групп (комбинированный подход)
        assign_groups(processes, visual_groups)

        # Применение цветов
        apply_colors(processes, color_map)

        # Шаг 5: Экспорт в Excel
        logger.info("Step 5: Exporting to Excel...")
        export_to_excel(list(processes.values()), args.output)

        # Статистика
        logger.info("=" * 80)
        logger.info(f"SUCCESS! Exported {len(processes)} processes")
        logger.info(f"Output file: {args.output}")

        # Статистика по уровням
        level_counts = {}
        for p in processes.values():
            level_counts[p.level] = level_counts.get(p.level, 0) + 1

        logger.info("Levels distribution:")
        for level in sorted(level_counts.keys()):
            logger.info(f"  Level {level}: {level_counts[level]} processes")

        # Статистика по статусам
        status_counts = {}
        for p in processes.values():
            status_counts[p.status] = status_counts.get(p.status, 0) + 1

        logger.info("Status distribution:")
        for status, count in status_counts.items():
            logger.info(f"  {status}: {count} processes")

        logger.info("=" * 80)

        return 0

    except KeyboardInterrupt:
        logger.warning("Export interrupted by user")
        return 1

    except Exception as e:
        logger.error(f"Export failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
