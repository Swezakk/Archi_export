"""
Построение иерархии бизнес-процессов
"""
import logging
from collections import deque
from typing import Dict, List, Tuple

from models import BusinessProcess

logger = logging.getLogger(__name__)


def build_hierarchy(processes: Dict[str, BusinessProcess], relations: List[Tuple[str, str, str]]) -> List[str]:
    """
    Связывает процессы через parent/child отношения

    Args:
        processes: Словарь {process_id: BusinessProcess}
        relations: Список кортежей [(parent_id, child_id, type)]

    Returns:
        Список ID корневых процессов
    """
    for parent_id, child_id, rel_type in relations:
        if parent_id not in processes:
            logger.warning(f"Parent process {parent_id} not found, skipping relation")
            continue

        if child_id not in processes:
            logger.warning(f"Child process {child_id} not found, skipping relation")
            continue

        # Добавляем связи
        processes[parent_id].children_ids.append(child_id)
        processes[child_id].parent_ids.append(parent_id)

    # Находим корневые процессы (без родителей)
    root_processes = [p_id for p_id, p in processes.items() if len(p.parent_ids) == 0]

    logger.info(f"Built hierarchy: {len(root_processes)} root processes")
    return root_processes


def calculate_levels(processes: Dict[str, BusinessProcess], root_processes: List[str]):
    """
    Вычисляет уровни процессов (BFS алгоритм)

    Args:
        processes: Словарь {process_id: BusinessProcess}
        root_processes: Список ID корневых процессов
    """
    queue = deque()
    visited = set()

    # Инициализация: корневые процессы = уровень 1
    for root_id in root_processes:
        processes[root_id].level = 1
        queue.append(root_id)
        visited.add(root_id)

    # BFS обход
    while queue:
        current_id = queue.popleft()
        current = processes[current_id]

        for child_id in current.children_ids:
            if child_id not in visited:
                processes[child_id].level = current.level + 1
                queue.append(child_id)
                visited.add(child_id)

    # Процессы без родителей и без уровня (изолированные)
    for p_id, process in processes.items():
        if process.level == 0:
            process.level = 1  # Считаем их корневыми
            logger.warning(f"Process '{process.name}' has no parent and no level, setting level=1")

    # Статистика по уровням
    level_counts = {}
    for p in processes.values():
        level_counts[p.level] = level_counts.get(p.level, 0) + 1

    logger.info(f"Level distribution: {level_counts}")


def detect_cycles(processes: Dict[str, BusinessProcess]) -> List[List[str]]:
    """
    Обнаруживает циклические связи в иерархии (DFS)

    Args:
        processes: Словарь {process_id: BusinessProcess}

    Returns:
        Список циклов [[process_id1, process_id2, ...], ...]
    """
    def dfs(node_id, visited, rec_stack, path):
        visited.add(node_id)
        rec_stack.add(node_id)
        path.append(node_id)

        process = processes.get(node_id)
        if process:
            for child_id in process.children_ids:
                if child_id not in visited:
                    cycle = dfs(child_id, visited, rec_stack, path.copy())
                    if cycle:
                        return cycle
                elif child_id in rec_stack:
                    # Найден цикл
                    cycle_start = path.index(child_id)
                    return path[cycle_start:] + [child_id]

        rec_stack.remove(node_id)
        return None

    cycles = []
    visited = set()

    for p_id in processes:
        if p_id not in visited:
            cycle = dfs(p_id, visited, set(), [])
            if cycle:
                cycles.append(cycle)

    if cycles:
        logger.warning(f"Detected {len(cycles)} cycles in hierarchy")
        for idx, cycle in enumerate(cycles):
            cycle_names = [processes[pid].name for pid in cycle if pid in processes]
            logger.warning(f"Cycle {idx + 1}: {' -> '.join(cycle_names)}")

    return cycles


def break_cycles(processes: Dict[str, BusinessProcess], cycles: List[List[str]]):
    """
    Разрывает циклические связи (удаляет последнюю связь в цикле)

    Args:
        processes: Словарь {process_id: BusinessProcess}
        cycles: Список циклов
    """
    for cycle in cycles:
        if len(cycle) >= 2:
            parent_id, child_id = cycle[-2], cycle[-1]

            if parent_id in processes and child_id in processes:
                parent = processes[parent_id]
                child = processes[child_id]

                if child_id in parent.children_ids:
                    parent.children_ids.remove(child_id)

                if parent_id in child.parent_ids:
                    child.parent_ids.remove(parent_id)

                logger.warning(f"Broke cycle: {parent.name} -> {child.name}")


def assign_groups(processes: Dict[str, BusinessProcess], visual_groups_map: Dict[str, str]):
    """
    Определяет группы процессов (комбинированный подход)

    Приоритет:
    1. Визуальная группа с диаграммы "ВУ_Карта БП"
    2. Визуальная группа с любой другой диаграммы
    3. Иерархическая группа (родительский процесс)
    4. Пустая группа

    Args:
        processes: Словарь {process_id: BusinessProcess}
        visual_groups_map: Словарь {process_id: group_name} с приоритизацией
    """
    for process_id, process in processes.items():
        # Приоритет 1: Визуальная группа (уже приоритизирована при парсинге)
        if process_id in visual_groups_map:
            process.group = visual_groups_map[process_id]

        # Приоритет 2: Иерархическая группа (родительский процесс)
        elif len(process.parent_ids) > 0:
            parent_id = process.parent_ids[0]
            parent = processes.get(parent_id)

            if parent:
                process.group = parent.name

            # Предупреждение о нескольких родителях
            if len(process.parent_ids) > 1:
                logger.warning(f"Process '{process.name}' has multiple parents, using first: '{parent.name if parent else 'Unknown'}'")

        # Fallback: пустая группа
        else:
            process.group = ""

    # Статистика
    group_counts = {}
    for p in processes.values():
        if p.group:
            group_counts[p.group] = group_counts.get(p.group, 0) + 1

    logger.info(f"Assigned groups to {len([p for p in processes.values() if p.group])} processes")
    logger.info(f"Found {len(group_counts)} unique groups")
