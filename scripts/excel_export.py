"""
Экспорт бизнес-процессов в Excel с форматированием
"""
import logging
from typing import List
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from models import BusinessProcess
from config import EXCEL_COLUMNS, EXCEL_SHEET_NAME

logger = logging.getLogger(__name__)


def export_to_excel(processes: List[BusinessProcess], output_path: str):
    """
    Экспортирует процессы в Excel с форматированием

    Args:
        processes: Список BusinessProcess объектов
        output_path: Путь к выходному Excel файлу
    """
    logger.info(f"Exporting {len(processes)} processes to Excel...")

    # Создание DataFrame
    data = []
    for process in sorted(processes, key=lambda p: (p.level, p.name)):
        row = {
            "Название процесса": process.name,
            "Группа процесса": process.group,
            "Владелец процесса": "",       # Пустое поле
            "Критичность": "",              # Пустое поле
            "Зрелость": "",                 # Пустое поле
            "Автоматизация": "",            # Пустое поле
            "Статус": process.status,
            "Уровень процесса": process.level,
            "Ссылка на BPMN": "",           # Пустое поле
            "Ссылка на excel": ""           # Пустое поле
        }
        data.append(row)

    df = pd.DataFrame(data, columns=EXCEL_COLUMNS)

    # Экспорт в Excel с форматированием
    logger.info(f"Writing to {output_path}...")

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=EXCEL_SHEET_NAME, index=False)

        workbook = writer.book
        worksheet = writer.sheets[EXCEL_SHEET_NAME]

        apply_formatting(worksheet, df)

    logger.info(f"Successfully exported to {output_path}")


def apply_formatting(worksheet, df):
    """
    Применяет форматирование к Excel листу

    Args:
        worksheet: Лист openpyxl
        df: DataFrame с данными
    """
    # Заголовки: синий фон, белый жирный текст
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    for cell in worksheet[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

    # Ширина столбцов
    column_widths = {
        'A': 50,  # Название процесса
        'B': 40,  # Группа процесса
        'C': 25,  # Владелец процесса
        'D': 15,  # Критичность
        'E': 15,  # Зрелость
        'F': 20,  # Автоматизация
        'G': 15,  # Статус
        'H': 15,  # Уровень процесса
        'I': 30,  # Ссылка на BPMN
        'J': 30,  # Ссылка на excel
    }

    for col, width in column_widths.items():
        worksheet.column_dimensions[col].width = width

    # Выравнивание
    for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
        row[0].alignment = Alignment(horizontal='left', wrap_text=True)    # Название
        row[1].alignment = Alignment(horizontal='left', wrap_text=True)    # Группа
        row[2].alignment = Alignment(horizontal='center')                   # Владелец
        row[3].alignment = Alignment(horizontal='center')                   # Критичность
        row[4].alignment = Alignment(horizontal='center')                   # Зрелость
        row[5].alignment = Alignment(horizontal='center')                   # Автоматизация
        row[6].alignment = Alignment(horizontal='center')                   # Статус
        row[7].alignment = Alignment(horizontal='center')                   # Уровень
        row[8].alignment = Alignment(horizontal='center')                   # Ссылка на BPMN
        row[9].alignment = Alignment(horizontal='center')                   # Ссылка на excel

    # Границы всех ячеек
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row,
                                   min_col=1, max_col=worksheet.max_column):
        for cell in row:
            cell.border = thin_border

    # Заморозка первой строки (заголовка)
    worksheet.freeze_panes = 'A2'

    logger.info(f"Applied formatting to {worksheet.max_row - 1} rows")
