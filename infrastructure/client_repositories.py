import json
import os
from abc import abstractmethod

from application.ports import Client_rep_base
from domain.client import Client, ClientShort


# Преобразователь клиента между доменом, кратким видом и форматами хранения
class ClientMapper:
    @staticmethod
    def to_short(client: Client) -> ClientShort:
        return ClientShort(client.client_id, client.get_initials(), client.phone)

    @staticmethod
    def to_dict(client: Client) -> dict:
        return {
            "client_id": client.client_id,
            "last_name": client.last_name,
            "first_name": client.first_name,
            "patronymic": client.patronymic,
            "passport_series": client.passport_series,
            "passport_number": client.passport_number,
            "phone": client.phone,
            "email": client.email,
        }

    # Разбирает JSON-строку в объект Client (вынесено из доменного слоя)
    @staticmethod
    def from_json(raw_json: str) -> Client:
        return Client(json.loads(raw_json))


# Базовый класс для файловых хранилищ клиентов
class Client_rep_file(Client_rep_base):
    def __init__(self, file_path: str):
        self._file_path = file_path
        self._clients: list[Client] = self.read_all()

    @abstractmethod
    def read_all(self) -> list[Client]:
        pass

    @abstractmethod
    def write_all(self) -> None:
        pass

    # Сортирует список клиентов в памяти по фамилии
    def sort_by_last_name(self) -> None:
        self._clients.sort(key=lambda c: (c.last_name, c.first_name, c.patronymic or ""))

    def get_by_id(self, client_id: int) -> Client | None:
        for client in self._clients:
            if client.client_id == client_id:
                return client
        return None

    # Возвращает k-ю страницу из n кратких объектов с сортировкой копии списка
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

    # Проверяет дубль паспорта, назначает новый ID и сохраняет файл
    def add(self, client: Client) -> Client:
        if client in self._clients:
            raise ValueError("Клиент с такими серией и номером паспорта уже существует")
        new_id = max((c.client_id for c in self._clients), default=0) + 1
        client.client_id = new_id
        self._clients.append(client)
        self.write_all()
        return client

    # Заменяет клиента по ID, не допуская дублирования чужого паспорта
    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        for i, existing in enumerate(self._clients):
            if existing.client_id == client_id:
                if any(c == new_client and c.client_id != client_id for c in self._clients):
                    raise ValueError("Клиент с такими серией и номером паспорта уже существует")
                new_client.client_id = client_id
                self._clients[i] = new_client
                self.write_all()
                return True
        return False

    def delete_by_id(self, client_id: int) -> bool:
        for i, existing in enumerate(self._clients):
            if existing.client_id == client_id:
                del self._clients[i]
                self.write_all()
                return True
        return False

    def get_count(self) -> int:
        return len(self._clients)


# Хранилище клиентов в JSON-файле
class Client_rep_json(Client_rep_file):
    def read_all(self) -> list[Client]:
        if not os.path.exists(self._file_path):
            return []
        with open(self._file_path, "r", encoding="utf-8") as file:
            raw = file.read().strip()
        if not raw:
            return []
        return [Client(item) for item in json.loads(raw)]

    def write_all(self) -> None:
        folder = os.path.dirname(self._file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        data = [ClientMapper.to_dict(c) for c in self._clients]
        with open(self._file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)


# Хранилище клиентов в YAML-файле
class Client_rep_yaml(Client_rep_file):
    def read_all(self) -> list[Client]:
        import yaml

        if not os.path.exists(self._file_path):
            return []
        with open(self._file_path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file) or []
        return [Client(item) for item in data]

    def write_all(self) -> None:
        import yaml

        folder = os.path.dirname(self._file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        data = [ClientMapper.to_dict(c) for c in self._clients]
        with open(self._file_path, "w", encoding="utf-8") as file:
            yaml.safe_dump(data, file, allow_unicode=True, sort_keys=False)


# Singleton-подключение к PostgreSQL
class DBConnection:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, dbname: str, user: str, password: str, host: str = "localhost", port: int = 5432):
        if getattr(self, "_initialized", False):
            return
        import psycopg2

        self._conn = psycopg2.connect(
            dbname=dbname, user=user, password=password, host=host, port=port
        )
        self._conn.autocommit = True
        self._initialized = True

    def execute(self, query: str, params: tuple = ()) -> int:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.rowcount

    def fetchone(self, query: str, params: tuple = ()) -> tuple | None:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()

    def fetchall(self, query: str, params: tuple = ()) -> list[tuple]:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()


# Хранилище клиентов в PostgreSQL
class Client_rep_DB:
    def __init__(self, dbname: str, user: str, password: str, host: str = "localhost", port: int = 5432):
        self._db = DBConnection(dbname, user, password, host, port)
        self._create_table()

    def _create_table(self) -> None:
        query = """
            CREATE TABLE IF NOT EXISTS clients (
                client_id SERIAL PRIMARY KEY,
                last_name VARCHAR(100) NOT NULL,
                first_name VARCHAR(100) NOT NULL,
                patronymic VARCHAR(100),
                passport_series VARCHAR(4) NOT NULL,
                passport_number VARCHAR(6) NOT NULL,
                phone VARCHAR(15) NOT NULL,
                email VARCHAR(100),
                UNIQUE (passport_series, passport_number)
            );
        """
        self._db.execute(query)

    # Преобразует строку таблицы (кортеж) в объект Client
    def _row_to_client(self, row: tuple) -> Client:
        return Client(
            client_id=row[0],
            last_name=row[1],
            first_name=row[2],
            patronymic=row[3],
            passport_series=row[4],
            passport_number=row[5],
            phone=row[6],
            email=row[7],
        )

    def get_by_id(self, client_id: int) -> Client | None:
        query = (
            "SELECT client_id, last_name, first_name, patronymic, "
            "passport_series, passport_number, phone, email "
            "FROM clients WHERE client_id = %s;"
        )
        row = self._db.fetchone(query, (client_id,))
        return self._row_to_client(row) if row else None

    # Получает k-ю страницу краткого списка с безопасной сортировкой по белому списку
    def get_k_n_short_list(
        self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        if k < 1 or n < 1:
            return []
        offset = (k - 1) * n
        direction = "DESC" if sort_dir == "desc" else "ASC"
        order_map = {
            "client_id": f"client_id {direction}",
            "fio": f"last_name {direction}, first_name {direction}, COALESCE(patronymic, '') {direction}",
            "phone": f"phone {direction}",
        }
        order_sql = order_map.get(sort_by, order_map["client_id"])
        query = (
            "SELECT client_id, last_name, first_name, patronymic, "
            "passport_series, passport_number, phone, email FROM clients "
            f"ORDER BY {order_sql} LIMIT %s OFFSET %s;"
        )
        rows = self._db.fetchall(query, (n, offset))
        return [ClientMapper.to_short(self._row_to_client(row)) for row in rows]

    def add(self, client: Client) -> Client:
        query = (
            "INSERT INTO clients (last_name, first_name, patronymic, "
            "passport_series, passport_number, phone, email) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING client_id;"
        )
        params = (
            client.last_name,
            client.first_name,
            client.patronymic,
            client.passport_series,
            client.passport_number,
            client.phone,
            client.email,
        )
        row = self._db.fetchone(query, params)
        client.client_id = row[0]
        return client

    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        query = (
            "UPDATE clients SET last_name = %s, first_name = %s, patronymic = %s, "
            "passport_series = %s, passport_number = %s, phone = %s, email = %s "
            "WHERE client_id = %s;"
        )
        params = (
            new_client.last_name,
            new_client.first_name,
            new_client.patronymic,
            new_client.passport_series,
            new_client.passport_number,
            new_client.phone,
            new_client.email,
            client_id,
        )
        return self._db.execute(query, params) > 0

    def delete_by_id(self, client_id: int) -> bool:
        return self._db.execute("DELETE FROM clients WHERE client_id = %s;", (client_id,)) > 0

    def get_count(self) -> int:
        row = self._db.fetchone("SELECT COUNT(*) FROM clients;")
        return int(row[0]) if row else 0


# Адаптер репозитория БД под общий контракт Client_rep_base
class Client_rep_DB_adapter(Client_rep_base):
    def __init__(self, db_rep: Client_rep_DB):
        self._db_rep = db_rep

    def get_by_id(self, client_id: int) -> Client | None:
        return self._db_rep.get_by_id(client_id)

    def get_k_n_short_list(
        self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        return self._db_rep.get_k_n_short_list(k, n, sort_by, sort_dir)

    def add(self, client: Client) -> Client:
        return self._db_rep.add(client)

    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        return self._db_rep.replace_by_id(client_id, new_client)

    def delete_by_id(self, client_id: int) -> bool:
        return self._db_rep.delete_by_id(client_id)

    def get_count(self) -> int:
        return self._db_rep.get_count()


# Обёртка-стратегия и простая фабрика для выбора хранилища клиентов
class ClientRepository:
    def __init__(self, source: str | dict | Client_rep_base):
        self._strategy: Client_rep_base = self._resolve_source(source)

    @staticmethod
    def _resolve_source(source: str | dict | Client_rep_base) -> Client_rep_base:
        if isinstance(source, Client_rep_base):
            return source
        if isinstance(source, str):
            lower = source.lower()
            if lower.endswith(".json"):
                return Client_rep_json(source)
            if lower.endswith((".yaml", ".yml")):
                return Client_rep_yaml(source)
            raise ValueError(f"Неподдерживаемый формат файла: {source}")
        if isinstance(source, dict):
            return Client_rep_DB_adapter(Client_rep_DB(**source))
        raise ValueError("Некорректный источник данных для ClientRepository")

    def set_source(self, source: str | dict | Client_rep_base) -> None:
        self._strategy = self._resolve_source(source)

    def get_by_id(self, client_id: int) -> Client | None:
        return self._strategy.get_by_id(client_id)

    def get_k_n_short_list(
        self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        return self._strategy.get_k_n_short_list(k, n, sort_by, sort_dir)

    def add(self, client: Client) -> Client:
        return self._strategy.add(client)

    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        return self._strategy.replace_by_id(client_id, new_client)

    def delete_by_id(self, client_id: int) -> bool:
        return self._strategy.delete_by_id(client_id)

    def get_count(self) -> int:
        return self._strategy.get_count()