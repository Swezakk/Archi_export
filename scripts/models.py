"""
Модели данных для бизнес-процессов ArchiMate
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class BusinessProcess:
    """Модель бизнес-процесса ArchiMate"""
    id: str                              # UUID процесса
    name: str                            # Название процесса
    file_path: str                       # Путь к XML файлу
    parent_ids: List[str] = field(default_factory=list)   # Родительские процессы (из связей)
    children_ids: List[str] = field(default_factory=list) # Дочерние процессы
    level: int = 0                       # Уровень в иерархии (1, 2, 3...)
    group: str = ""                      # Группа процесса (визуальная или родительский процесс)
    fill_color: Optional[str] = None     # Цвет из диаграммы (#RRGGBB)
    status: str = "Описан"               # Статус по маппингу цвета

    def __repr__(self):
        return f"BusinessProcess(id='{self.id}', name='{self.name}', level={self.level}, group='{self.group}')"


class HierarchyTree:
    """Дерево иерархии бизнес-процессов"""

    def __init__(self):
        self.processes: Dict[str, BusinessProcess] = {}
        self.root_processes: List[str] = []
        self.relations: List[tuple] = []  # [(parent_id, child_id, type)]

    def add_process(self, process: BusinessProcess):
        """Добавить процесс в дерево"""
        self.processes[process.id] = process

    def add_relation(self, parent_id: str, child_id: str, rel_type: str):
        """Добавить связь между процессами"""
        self.relations.append((parent_id, child_id, rel_type))

    def get_process(self, process_id: str) -> Optional[BusinessProcess]:
        """Получить процесс по ID"""
        return self.processes.get(process_id)

    def get_root_processes(self) -> List[BusinessProcess]:
        """Получить корневые процессы (без родителей)"""
        return [self.processes[pid] for pid in self.root_processes]

    def __len__(self):
        return len(self.processes)

    def __repr__(self):
        return f"HierarchyTree(processes={len(self.processes)}, relations={len(self.relations)}, roots={len(self.root_processes)})"
