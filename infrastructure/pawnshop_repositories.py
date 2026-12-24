import json
import os

from application.ports import Client_rep_base
from domain.client import Client, ClientShort
from domain.entities import Category, Contract, Pledge
from infrastructure.client_repositories import ClientMapper


# Читает список словарей из JSON-файла
def _load_json_list(file_path: str) -> list[dict]:
    if not os.path.exists(file_path):
        return []
    with open(file_path, "r", encoding="utf-8") as file:
        raw = file.read().strip()
    return json.loads(raw) if raw else []


# Сохраняет список словарей в JSON-файл
def _save_json_list(file_path: str, data: list[dict]) -> None:
    folder = os.path.dirname(file_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


# Переводит категорию в словарь для JSON
def _category_to_dict(c: Category) -> dict:
    return {
        "category_id": c.category_id,
        "name": c.name,
        "description": c.description,
    }


# Переводит залог в словарь для JSON (Decimal пишем строкой ради точности)
def _pledge_to_dict(p: Pledge) -> dict:
    return {
        "pledge_id": p.pledge_id,
        "category_id": p.category_id,
        "name": p.name,
        "estimated_value": str(p.estimated_value),
        "condition_notes": p.condition_notes,
    }


# Переводит договор в словарь для JSON
def _contract_to_dict(d: Contract) -> dict:
    return {
        "contract_id": d.contract_id,
        "client_id": d.client_id,
        "pledge_id": d.pledge_id,
        "loan_amount": str(d.loan_amount),
        "daily_rate": str(d.daily_rate),
        "issue_date": d.issue_date.isoformat(),
        "due_date": d.due_date.isoformat(),
        "status": d.status.value,
    }


# Хранилище клиентов в памяти (для тестов без диска и БД)
class InMemoryClientRepository(Client_rep_base):
    def __init__(self):
        self._clients: list[Client] = []

    def get_by_id(self, client_id: int) -> Client | None:
        return next((c for c in self._clients if c.client_id == client_id), None)

    def get_k_n_short_list(
        self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        if k < 1 or n < 1:
            return []
        sort_keys = {
            "client_id": lambda c: c.client_id,
            "fio": lambda c: (c.last_name, c.first_name, c.patronymic or ""),
            "phone": lambda c: c.phone,
        }
        key_func = sort_keys.get(sort_by, sort_keys["client_id"])
        sorted_clients = sorted(self._clients, key=key_func, reverse=(sort_dir == "desc"))
        start = (k - 1) * n
        return [ClientMapper.to_short(c) for c in sorted_clients[start : start + n]]

    def add(self, client: Client) -> Client:
        if client in self._clients:
            raise ValueError("Клиент с такими серией и номером паспорта уже существует")
        client.client_id = max((c.client_id for c in self._clients), default=0) + 1
        self._clients.append(client)
        return client

    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        for i, existing in enumerate(self._clients):
            if existing.client_id == client_id:
                if any(c == new_client and c.client_id != client_id for c in self._clients):
                    raise ValueError("Клиент с такими серией и номером паспорта уже существует")
                new_client.client_id = client_id
                self._clients[i] = new_client
                return True
        return False

    def delete_by_id(self, client_id: int) -> bool:
        for i, existing in enumerate(self._clients):
            if existing.client_id == client_id:
                del self._clients[i]
                return True
        return False

    def get_count(self) -> int:
        return len(self._clients)


# Хранилище категорий в памяти
class InMemoryCategoryRepository:
    def __init__(self):
        self._items: list[Category] = []

    # Хук для сохранения на диск (в памяти ничего не делает)
    def _persist(self) -> None:
        pass

    def get_by_id(self, category_id: int) -> Category | None:
        return next((c for c in self._items if c.category_id == category_id), None)

    def get_all(self) -> list[Category]:
        return list(self._items)

    def add(self, category: Category) -> Category:
        if category in self._items:
            raise ValueError("Категория с таким названием уже существует")
        category.category_id = max((c.category_id for c in self._items), default=0) + 1
        self._items.append(category)
        self._persist()
        return category

    def replace_by_id(self, category_id: int, new_category: Category) -> bool:
        for i, existing in enumerate(self._items):
            if existing.category_id == category_id:
                if any(c == new_category and c.category_id != category_id for c in self._items):
                    raise ValueError("Категория с таким названием уже существует")
                new_category.category_id = category_id
                self._items[i] = new_category
                self._persist()
                return True
        return False

    def delete_by_id(self, category_id: int) -> bool:
        for i, existing in enumerate(self._items):
            if existing.category_id == category_id:
                del self._items[i]
                self._persist()
                return True
        return False


# JSON-хранилище категорий
class JsonCategoryRepository(InMemoryCategoryRepository):
    def __init__(self, file_path: str):
        super().__init__()
        self._file_path = file_path
        self._items = [Category(**item) for item in _load_json_list(file_path)]

    def _persist(self) -> None:
        _save_json_list(self._file_path, [_category_to_dict(c) for c in self._items])


# Хранилище предметов залога в памяти
class InMemoryPledgeRepository:
    def __init__(self):
        self._items: list[Pledge] = []

    def _persist(self) -> None:
        pass

    def get_by_id(self, pledge_id: int) -> Pledge | None:
        return next((p for p in self._items if p.pledge_id == pledge_id), None)

    def get_all(self) -> list[Pledge]:
        return list(self._items)

    # Проверяет, есть ли залоги в указанной категории
    def exists_by_category(self, category_id: int) -> bool:
        return any(p.category_id == category_id for p in self._items)

    def add(self, pledge: Pledge) -> Pledge:
        pledge.pledge_id = max((p.pledge_id for p in self._items), default=0) + 1
        self._items.append(pledge)
        self._persist()
        return pledge

    def replace_by_id(self, pledge_id: int, new_pledge: Pledge) -> bool:
        for i, existing in enumerate(self._items):
            if existing.pledge_id == pledge_id:
                new_pledge.pledge_id = pledge_id
                self._items[i] = new_pledge
                self._persist()
                return True
        return False

    def delete_by_id(self, pledge_id: int) -> bool:
        for i, existing in enumerate(self._items):
            if existing.pledge_id == pledge_id:
                del self._items[i]
                self._persist()
                return True
        return False


# JSON-хранилище предметов залога
class JsonPledgeRepository(InMemoryPledgeRepository):
    def __init__(self, file_path: str):
        super().__init__()
        self._file_path = file_path
        self._items = [Pledge(**item) for item in _load_json_list(file_path)]

    def _persist(self) -> None:
        _save_json_list(self._file_path, [_pledge_to_dict(p) for p in self._items])


# Хранилище договоров займа в памяти
class InMemoryContractRepository:
    def __init__(self):
        self._items: list[Contract] = []

    def _persist(self) -> None:
        pass

    def get_by_id(self, contract_id: int) -> Contract | None:
        return next((d for d in self._items if d.contract_id == contract_id), None)

    def get_all(self) -> list[Contract]:
        return list(self._items)

    # Ищет договор по ID залога (контроль связи 1:1)
    def find_by_pledge_id(self, pledge_id: int) -> Contract | None:
        return next((d for d in self._items if d.pledge_id == pledge_id), None)

    # Проверяет, оформлены ли договоры на клиента
    def exists_by_client(self, client_id: int) -> bool:
        return any(d.client_id == client_id for d in self._items)

    def add(self, contract: Contract) -> Contract:
        if contract in self._items:
            raise ValueError("Для этого залога уже оформлен договор")
        contract.contract_id = max((d.contract_id for d in self._items), default=0) + 1
        self._items.append(contract)
        self._persist()
        return contract

    def replace_by_id(self, contract_id: int, new_contract: Contract) -> bool:
        for i, existing in enumerate(self._items):
            if existing.contract_id == contract_id:
                if any(d == new_contract and d.contract_id != contract_id for d in self._items):
                    raise ValueError("Для этого залога уже оформлен договор")
                new_contract.contract_id = contract_id
                self._items[i] = new_contract
                self._persist()
                return True
        return False

    def delete_by_id(self, contract_id: int) -> bool:
        for i, existing in enumerate(self._items):
            if existing.contract_id == contract_id:
                del self._items[i]
                self._persist()
                return True
        return False


# JSON-хранилище договоров займа
class JsonContractRepository(InMemoryContractRepository):
    def __init__(self, file_path: str):
        super().__init__()
        self._file_path = file_path
        self._items = [Contract(**item) for item in _load_json_list(file_path)]

    def _persist(self) -> None:
        _save_json_list(self._file_path, [_contract_to_dict(d) for d in self._items])