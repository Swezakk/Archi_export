"""
Парсеры XML для ArchiMate модели
"""
import glob
import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple, Optional

from models import BusinessProcess
from config import MASTER_DIAGRAM_NAME

logger = logging.getLogger(__name__)

# XML namespaces
NS = {
    'archimate': 'http://www.archimatetool.com/archimate',
    'xsi': 'http://www.w3.org/2001/XMLSchema-instance'
}


def extract_id_from_href(href: str) -> str:
    """
    Извлечь ID процесса из href
    Пример: "BusinessProcess_id-XXX.xml#id-XXX" -> "id-XXX"
    """
    return href.split('#')[-1]


def parse_processes(model_dir: str) -> Dict[str, BusinessProcess]:
    """
    Парсит все бизнес-процессы из папки business/

    Args:
        model_dir: Путь к папке model

    Returns:
        Словарь {process_id: BusinessProcess}
    """
    business_dir = Path(model_dir) / "business"
    process_files = glob.glob(str(business_dir / "BusinessProcess_*.xml"))

    processes = {}

    for file_path in process_files:
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()

            process_id = root.attrib.get('id')
            process_name = root.attrib.get('name', 'Unnamed Process')

            if not process_id:
                logger.error(f"Missing 'id' in {file_path}")
                continue

            process = BusinessProcess(
                id=process_id,
                name=process_name,
                file_path=file_path,
                parent_ids=[],
                children_ids=[],
                level=0,
                group="",
                fill_color=None,
                status="Описан"
            )

            processes[process_id] = process

        except ET.ParseError as e:
            logger.error(f"XML parse error in {file_path}: {e}")
            continue
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path}: {e}")
            continue

    logger.info(f"Parsed {len(processes)} business processes")
    return processes


def parse_relations(model_dir: str) -> List[Tuple[str, str, str]]:
    """
    Парсит все связи композиции и агрегации

    Args:
        model_dir: Путь к папке model

    Returns:
        Список кортежей [(parent_id, child_id, type)]
    """
    relations_dir = Path(model_dir) / "relations"

    composition_files = glob.glob(str(relations_dir / "CompositionRelationship_*.xml"))
    aggregation_files = glob.glob(str(relations_dir / "AggregationRelationship_*.xml"))

    all_relations = []

    for file_path in composition_files + aggregation_files:
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()

            source_elem = root.find('source', NS)
            target_elem = root.find('target', NS)

            if source_elem is None or target_elem is None:
                logger.warning(f"Missing source or target in {file_path}")
                continue

            # Проверка типа элементов
            source_type = source_elem.attrib.get(f'{{{NS["xsi"]}}}type', '')
            target_type = target_elem.attrib.get(f'{{{NS["xsi"]}}}type', '')

            # Фильтрация: только связи между бизнес-процессами
            if 'BusinessProcess' not in source_type or 'BusinessProcess' not in target_type:
                continue

            # Извлечение ID из href
            source_href = source_elem.attrib.get('href', '')
            target_href = target_elem.attrib.get('href', '')

            if not source_href or not target_href:
                logger.warning(f"Missing href in {file_path}")
                continue

            source_id = extract_id_from_href(source_href)
            target_id = extract_id_from_href(target_href)

            rel_type = 'composition' if 'Composition' in file_path else 'aggregation'

            all_relations.append((source_id, target_id, rel_type))

        except ET.ParseError as e:
            logger.error(f"XML parse error in {file_path}: {e}")
            continue
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path}: {e}")
            continue

    logger.info(f"Parsed {len(all_relations)} relations (composition/aggregation)")
    return all_relations


def parse_diagram_groups(root: ET.Element) -> Dict[str, str]:
    """
    Рекурсивно извлекает визуальные группы и процессы внутри них

    Args:
        root: Корневой элемент диаграммы

    Returns:
        Словарь {process_id: group_name}
    """
    groups_map = {}
    logger.debug(f"Parsing diagram groups from {root.attrib.get('name', 'Unknown')}")

    def traverse(element, current_group=None):
        """Рекурсивный обход элементов"""
        # Проверяем тип элемента
        elem_type = element.attrib.get(f'{{{NS["xsi"]}}}type', '')
        logger.debug(f"  Element type: {elem_type}, current_group: {current_group}")

        # Если это DiagramModelGroup - запоминаем имя группы
        if 'DiagramModelGroup' in elem_type:
            group_name = element.attrib.get('name')
            if group_name:
                current_group = group_name

        # Если это DiagramModelArchimateObject - извлекаем процесс
        if 'DiagramModelArchimateObject' in elem_type:
            # Попробуем разные варианты поиска archimateElement
            archimate_elem = element.find('archimateElement')  # Без namespace
            if archimate_elem is None:
                archimate_elem = element.find(f'{{{NS["archimate"]}}}archimateElement')  # С namespace

            if archimate_elem is not None:
                elem_archimate_type = archimate_elem.attrib.get(f'{{{NS["xsi"]}}}type', '')
                logger.debug(f"    Found archimateElement: {elem_archimate_type}")

                if 'BusinessProcess' in elem_archimate_type:
                    href = archimate_elem.attrib.get('href', '')
                    if href:
                        process_id = extract_id_from_href(href)
                        logger.debug(f"    Process ID: {process_id}, Group: {current_group}")

                        # Если процесс внутри группы - сохраняем связь
                        if current_group:
                            groups_map[process_id] = current_group
            else:
                logger.debug(f"    No archimateElement found in DiagramModelArchimateObject")

        # Рекурсивно обходим вложенные элементы
        for child in element.findall('children'):
            traverse(child, current_group)

    traverse(root)
    return groups_map


def parse_diagrams(model_dir: str) -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Парсит все диаграммы для извлечения цветов и визуальных групп

    Args:
        model_dir: Путь к папке model

    Returns:
        Два словаря: ({process_id: fill_color}, {process_id: group_name})
    """
    diagrams_dir = Path(model_dir) / "diagrams"
    # Рекурсивный поиск диаграмм (включая подпапки)
    diagram_files = glob.glob(str(diagrams_dir / "**" / "ArchimateDiagramModel_*.xml"), recursive=True)

    color_map = {}
    visual_groups = {}

    master_color_map = {}
    master_visual_groups = {}

    for file_path in diagram_files:
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()

            diagram_name = root.attrib.get('name', '')
            is_master = MASTER_DIAGRAM_NAME in diagram_name

            # Парсинг визуальных групп
            groups = parse_diagram_groups(root)

            # Парсинг цветов (рекурсивно)
            colors = {}

            def extract_colors(element):
                """Рекурсивно извлекает цвета из элементов"""
                elem_type = element.attrib.get(f'{{{NS["xsi"]}}}type', '')

                if 'DiagramModelArchimateObject' in elem_type:
                    fill_color = element.attrib.get('fillColor')

                    # Попробуем разные варианты поиска archimateElement
                    archimate_elem = element.find('archimateElement')  # Без namespace
                    if archimate_elem is None:
                        archimate_elem = element.find(f'{{{NS["archimate"]}}}archimateElement')  # С namespace

                    if archimate_elem is not None:
                        elem_archimate_type = archimate_elem.attrib.get(f'{{{NS["xsi"]}}}type', '')

                        if 'BusinessProcess' in elem_archimate_type:
                            href = archimate_elem.attrib.get('href', '')
                            if href:
                                process_id = extract_id_from_href(href)

                                # Сохраняем цвет (если есть)
                                if fill_color:
                                    colors[process_id] = fill_color

                # Рекурсивно обходим вложенные элементы
                for child in element.findall('children'):
                    extract_colors(child)

            extract_colors(root)

            # Если это главная диаграмма - сохраняем отдельно
            if is_master:
                master_color_map.update(colors)
                master_visual_groups.update(groups)
            else:
                # Добавляем только если процесс ещё не был найден
                for process_id, color in colors.items():
                    if process_id not in color_map:
                        color_map[process_id] = color

                for process_id, group in groups.items():
                    if process_id not in visual_groups:
                        visual_groups[process_id] = group

        except ET.ParseError as e:
            logger.error(f"XML parse error in {file_path}: {e}")
            continue
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path}: {e}")
            continue

    # Приоритет главной диаграмме
    color_map.update(master_color_map)
    visual_groups.update(master_visual_groups)

    logger.info(f"Parsed colors for {len(color_map)} processes")
    logger.info(f"Parsed visual groups for {len(visual_groups)} processes")

    return color_map, visual_groups
