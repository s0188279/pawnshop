import json
import os
import re
from abc import ABC, abstractmethod

import psycopg2
import yaml

class Client:
    def __init__(self, *args, **kwargs):
        if len(args) == 1 and not kwargs:
            raw = args[0]
            if isinstance(raw, dict):
                self._init_from_dict(raw)
                return
            if isinstance(raw, str):
                raw = raw.strip()
                if raw.startswith("{"):
                    self._init_from_dict(json.loads(raw))
                else:
                    self._init_from_string(raw)
                return
            raise TypeError("Неизвестный формат данных")
        self._init_standard(*args, **kwargs)

    # Стандартная инициализация
    def _init_standard(
        self,
        client_id: int,
        last_name: str,
        first_name: str,
        passport_series: str,
        passport_number: str,
        phone: str,
        patronymic: str | None = None,
        email: str | None = None,
    ):
        self.client_id = client_id
        self.last_name = last_name
        self.first_name = first_name
        self.patronymic = patronymic
        self.passport_series = passport_series
        self.passport_number = passport_number
        self.phone = phone
        self.email = email

    # Распаковка из словаря
    def _init_from_dict(self, data: dict):
        self._init_standard(
            client_id=int(data["client_id"]),
            last_name=data["last_name"],
            first_name=data["first_name"],
            passport_series=str(data["passport_series"]),
            passport_number=str(data["passport_number"]),
            phone=str(data["phone"]),
            patronymic=data.get("patronymic"),
            email=data.get("email"),
        )

    # Парсинг строки с разделителями
    def _init_from_string(self, str_data: str, sep: str = ";"):
        p = [x.strip() for x in str_data.split(sep)]
        self._init_standard(
            client_id=int(p[0]),
            last_name=p[1],
            first_name=p[2],
            patronymic=p[3] if p[3] and p[3] != "None" else None,
            passport_series=p[4],
            passport_number=p[5],
            phone=p[6],
            email=p[7] if len(p) > 7 and p[7] and p[7] != "None" else None,
        )

    @staticmethod
    def _validate_regex(value: str, pattern: str, field_name: str):
        if not isinstance(value, str) or not re.match(pattern, value):
            raise ValueError(f"Некорректный формат поля «{field_name}»: {value}")

    @staticmethod
    def validate_id(client_id: int):
        if not isinstance(client_id, int) or client_id <= 0:
            raise ValueError("ID должен быть числом > 0")

    @staticmethod
    def validate_name(name: str, field_name: str = "ФИО"):
        Client._validate_regex(name, r"^[A-Za-zА-Яа-яЁё\-]+$", field_name)

    @staticmethod
    def validate_phone(phone: str):
        Client._validate_regex(phone, r"^(\+7|8)\d{10}$", "Номер телефона")

    @staticmethod
    def validate_passport_series(series: str):
        Client._validate_regex(series, r"^\d{4}$", "Серия паспорта")

    @staticmethod
    def validate_passport_number(number: str):
        Client._validate_regex(number, r"^\d{6}$", "Номер паспорта")

    @staticmethod
    def validate_email(email: str | None):
        if email:
            Client._validate_regex(
                email, r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "Email"
            )

    @property
    def client_id(self) -> int:
        return self._client_id

    @client_id.setter
    def client_id(self, value: int):
        self.validate_id(value)
        self._client_id = value

    @property
    def last_name(self) -> str:
        return self._last_name

    @last_name.setter
    def last_name(self, value: str):
        self.validate_name(value, "Фамилия")
        self._last_name = value.capitalize()

    @property
    def first_name(self) -> str:
        return self._first_name

    @first_name.setter
    def first_name(self, value: str):
        self.validate_name(value, "Имя")
        self._first_name = value.capitalize()

    @property
    def patronymic(self) -> str | None:
        return self._patronymic

    @patronymic.setter
    def patronymic(self, value: str | None):
        if value:
            self.validate_name(value, "Отчество")
            self._patronymic = value.capitalize()
        else:
            self._patronymic = None

    @property
    def passport_series(self) -> str:
        return self._passport_series

    @passport_series.setter
    def passport_series(self, value: str):
        self.validate_passport_series(value)
        self._passport_series = value

    @property
    def passport_number(self) -> str:
        return self._passport_number

    @passport_number.setter
    def passport_number(self, value: str):
        self.validate_passport_number(value)
        self._passport_number = value

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str):
        self.validate_phone(value)
        self._phone = value

    @property
    def email(self) -> str | None:
        return self._email

    @email.setter
    def email(self, value: str | None):
        self.validate_email(value)
        self._email = value

    def get_initials(self) -> str:
        patr = f" {self.patronymic[0]}." if self.patronymic else ""
        return f"{self.last_name} {self.first_name[0]}.{patr}"

    def __str__(self) -> str:
        return f"Клиент #{self.client_id}: {self.last_name} {self.first_name} | Паспорт: {self.passport_series} {self.passport_number} | Тел: {self.phone}"

    def __repr__(self) -> str:
        return f"Client(id={self.client_id}, name='{self.get_initials()}', passport='{self.passport_series} {self.passport_number}')"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Client):
            return False
        return (
            self.passport_series == other.passport_series
            and self.passport_number == other.passport_number
        )


class ClientShort:
    def __init__(self, client_id: int, initials: str, phone: str):
        self._client_id = client_id
        self._initials = initials
        self._phone = phone

    @property
    def client_id(self) -> int:
        return self._client_id

    @property
    def initials(self) -> str:
        return self._initials

    @property
    def phone(self) -> str:
        return self._phone

    def __str__(self) -> str:
        return f"#{self.client_id} {self.initials} | {self.phone}"

    def __repr__(self) -> str:
        return f"ClientShort(id={self.client_id}, initials='{self.initials}', phone='{self.phone}')"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ClientShort):
            return False
        return self.client_id == other.client_id and self.phone == other.phone


class ClientMapper:
    # Преобразует полного клиента в шорт-версию
    @staticmethod
    def to_short(client: Client) -> ClientShort:
        return ClientShort(
            client_id=client.client_id,
            initials=client.get_initials(),
            phone=client.phone,
        )

    # Переводит клиента в словарь для записи в файл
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


class Client_rep_base(ABC):
    # Общий интерфейс для всех репозиториев (файлы и БД)
    @abstractmethod
    def get_by_id(self, client_id: int) -> Client | None:
        pass

    @abstractmethod
    def get_k_n_short_list(
            self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        pass

    @abstractmethod
    def add(self, client: Client) -> Client:
        pass

    @abstractmethod
    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        pass

    @abstractmethod
    def delete_by_id(self, client_id: int) -> bool:
        pass

    @abstractmethod
    def get_count(self) -> int:
        pass


class Client_rep_file(Client_rep_base):
    def __init__(self, file_path: str):
        self._file_path = file_path
        self._clients: list[Client] = []
        self.read_all()

    # Абстрактный метод чтения (реализуется в наследниках)
    @abstractmethod
    def read_all(self) -> list[Client]:
        pass

    # Абстрактный метод записи (реализуется в наследниках)
    @abstractmethod
    def write_all(self) -> None:
        pass

    # Поиск клиента по ID
    def get_by_id(self, client_id: int) -> Client | None:
        for client in self._clients:
            if client.client_id == client_id:
                return client
        return None

    # Возвращает k-ю страницу из n кратких объектов с сортировкой
    def get_k_n_short_list(
            self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        sort_keys = {
            "client_id": lambda c: c.client_id,
            "fio": lambda c: (c.last_name, c.first_name, c.patronymic or ""),
            "phone": lambda c: c.phone,
        }
        key_func = sort_keys.get(sort_by, sort_keys["client_id"])
        reverse = sort_dir == "desc"
        sorted_clients = sorted(self._clients, key=key_func, reverse=reverse)
        start = (k - 1) * n
        end = start + n
        page = sorted_clients[start:end]
        return [ClientMapper.to_short(c) for c in page]

    # Сортировка списка по фамилии
    def sort_by_last_name(self) -> None:
        self._clients.sort(key=lambda c: c.last_name)

    # Добавление клиента с генерацией нового ID
    def add(self, client: Client) -> Client:
        if client in self._clients:
            raise ValueError("Клиент с таким паспортом уже есть в базе")
        new_id = max((c.client_id for c in self._clients), default=0) + 1
        client.client_id = new_id
        self._clients.append(client)
        self.write_all()
        return client

    # Замена клиента по ID
    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        for i, client in enumerate(self._clients):
            if client.client_id == client_id:
                new_client.client_id = client_id
                self._clients[i] = new_client
                self.write_all()
                return True
        return False

    # Удаление клиента по ID
    def delete_by_id(self, client_id: int) -> bool:
        for i, client in enumerate(self._clients):
            if client.client_id == client_id:
                del self._clients[i]
                self.write_all()
                return True
        return False

    # Количество клиентов в списке
    def get_count(self) -> int:
        return len(self._clients)


class Client_rep_json(Client_rep_file):
    # Чтение всех клиентов из JSON-файла
    def read_all(self) -> list[Client]:
        if not os.path.exists(self._file_path):
            self._clients = []
            return self._clients
        with open(self._file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self._clients = [Client(item) for item in data]
        return self._clients

    # Запись всех клиентов в JSON-файл
    def write_all(self) -> None:
        data = [ClientMapper.to_dict(c) for c in self._clients]
        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)


class Client_rep_yaml(Client_rep_file):
    # Чтение всех клиентов из YAML-файла
    def read_all(self) -> list[Client]:
        if not os.path.exists(self._file_path):
            self._clients = []
            return self._clients
        with open(self._file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or []
            self._clients = [Client(item) for item in data]
        return self._clients

    # Запись всех клиентов в YAML-файл
    def write_all(self) -> None:
        data = [ClientMapper.to_dict(c) for c in self._clients]
        with open(self._file_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


class DBConnection:
    _instance = None

    # Паттерн Одиночка: создаем экземпляр только один раз
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    # Подключаемся к БД один раз при первом создании
    def __init__(
        self, dbname: str, user: str, password: str, host: str = "localhost", port: int = 5432
    ):
        if self._initialized:
            return
        self._conn = psycopg2.connect(
            dbname=dbname, user=user, password=password, host=host, port=port
        )
        self._conn.autocommit = True
        self._initialized = True

    # Выполняет запрос без возврата строк (CREATE, UPDATE, DELETE)
    def execute(self, query: str, params: tuple | None = None) -> int:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.rowcount

    # Выполняет запрос и возвращает одну строку
    def fetchone(self, query: str, params: tuple | None = None) -> tuple | None:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()

    # Выполняет запрос и возвращает все строки
    def fetchall(self, query: str, params: tuple | None = None) -> list[tuple]:
        with self._conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()


class Client_rep_DB:
    def __init__(
        self, dbname: str, user: str, password: str, host: str = "localhost", port: int = 5432
    ):
        self._db = DBConnection(dbname, user, password, host, port)
        self._create_table()

    # Создает таблицу, если ее еще нет
    def _create_table(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS clients (
            client_id SERIAL PRIMARY KEY,
            last_name VARCHAR(100) NOT NULL,
            first_name VARCHAR(100) NOT NULL,
            patronymic VARCHAR(100),
            passport_series VARCHAR(4) NOT NULL,
            passport_number VARCHAR(6) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            email VARCHAR(100),
            UNIQUE (passport_series, passport_number)
        );
        """
        self._db.execute(query)

    # Преобразует строку из БД в объект Client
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

    # Получить клиента по ID
    def get_by_id(self, client_id: int) -> Client | None:
        query = "SELECT client_id, last_name, first_name, patronymic, passport_series, passport_number, phone, email FROM clients WHERE client_id = %s;"
        row = self._db.fetchone(query, (client_id,))
        return self._row_to_client(row) if row else None

    # Получить k-ю страницу из n кратких объектов с сортировкой
    def get_k_n_short_list(
            self, k: int, n: int, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> list[ClientShort]:
        offset = (k - 1) * n
        direction = "DESC" if sort_dir == "desc" else "ASC"
        order_map = {
            "client_id": f"client_id {direction}",
            "fio": f"last_name {direction}, first_name {direction}, COALESCE(patronymic, '') {direction}",
            "phone": f"phone {direction}",
        }
        order_sql = order_map.get(sort_by, order_map["client_id"])
        query = (
            "SELECT client_id, last_name, first_name, patronymic, passport_series, "
            "passport_number, phone, email FROM clients "
            f"ORDER BY {order_sql} LIMIT %s OFFSET %s;"
        )
        rows = self._db.fetchall(query, (n, offset))
        return [ClientMapper.to_short(self._row_to_client(row)) for row in rows]

    # Добавить клиента и вернуть его с новым ID из БД
    def add(self, client: Client) -> Client:
        query = """
        INSERT INTO clients (last_name, first_name, patronymic, passport_series, passport_number, phone, email)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING client_id;
        """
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

    # Заменить клиента по ID
    def replace_by_id(self, client_id: int, new_client: Client) -> bool:
        query = """
        UPDATE clients
        SET last_name = %s, first_name = %s, patronymic = %s,
            passport_series = %s, passport_number = %s, phone = %s, email = %s
        WHERE client_id = %s;
        """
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

    # Удалить клиента по ID
    def delete_by_id(self, client_id: int) -> bool:
        query = "DELETE FROM clients WHERE client_id = %s;"
        return self._db.execute(query, (client_id,)) > 0

    # Получить количество клиентов в БД
    def get_count(self) -> int:
        query = "SELECT COUNT(*) FROM clients;"
        return self._db.fetchone(query)[0]


class Client_rep_DB_adapter(Client_rep_base):
    # Паттерн Адаптер: оборачивает Client_rep_DB под общий интерфейс Client_rep_base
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

class ClientRepository:
    def __init__(self, source: str | dict | Client_rep_base):
        self._strategy: Client_rep_base = self._resolve_source(source)

    # Выбираем нужный репозиторий по типу входных данных
    def _resolve_source(self, source: str | dict | Client_rep_base) -> Client_rep_base:
        if isinstance(source, Client_rep_base):
            return source
        if isinstance(source, str):
            if source.endswith(".json"):
                return Client_rep_json(source)
            if source.endswith((".yaml", ".yml")):
                return Client_rep_yaml(source)
            raise ValueError("Неподдерживаемый формат файла (нужен .json или .yaml)")
        if isinstance(source, dict):
            return Client_rep_DB_adapter(Client_rep_DB(**source))
        raise TypeError("Ожидается путь к файлу, словарь настроек БД или объект репозитория")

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

if __name__ == "__main__":
    # Удаляем старые тестовые файлы, чтобы скрипт можно было запускать сколько угодно раз
    for filename in ("clients.json", "clients.yaml"):
        if os.path.exists(filename):
            os.remove(filename)

    # 1. Создаем 3 тестовых клиентов
    c1 = Client(
        client_id=1,
        last_name="Иванов",
        first_name="Иван",
        patronymic="Иванович",
        passport_series="1234",
        passport_number="567890",
        phone="+79991112233",
        email="ivanov@mail.ru",
    )
    c2 = Client(
        client_id=2,
        last_name="Петрова",
        first_name="Анна",
        patronymic="Сергеевна",
        passport_series="4321",
        passport_number="098765",
        phone="+79994445566",
        email="petrova@mail.ru",
    )
    c3 = Client(
        client_id=3,
        last_name="Сидоров",
        first_name="Максим",
        passport_series="1111",
        passport_number="222333",
        phone="+79997778899",
    )

    # 2. Записываем клиентов в JSON (файл clients.json создастся сам)
    print("--- Работа с JSON ---")
    json_repo = ClientRepository("clients.json")
    json_repo.add(c1)
    json_repo.add(c2)
    json_repo.add(c3)

    print("Всего клиентов в JSON:", json_repo.get_count())

    # Читаем одного по ID и первую страницу (2 элемента)
    print("Клиент с ID 1:", json_repo.get_by_id(1))
    print("1-я страница (по 2 шт):", json_repo.get_k_n_short_list(1, 2))

    # 3. Переносим всех клиентов из JSON в YAML (файл clients.yaml создастся сам)
    print("\n--- Перенос из JSON в YAML ---")
    yaml_repo = ClientRepository("clients.yaml")
    for client_id in range(1, json_repo.get_count() + 1):
        client = json_repo.get_by_id(client_id)
        if client:
            yaml_repo.add(client)

    print("Всего клиентов в YAML:", yaml_repo.get_count())
    print("Клиент с ID 2 из YAML:", yaml_repo.get_by_id(2))

    # 4. Проверяем удаление в YAML
    yaml_repo.delete_by_id(3)
    print("После удаления ID 3 в YAML осталось:", yaml_repo.get_count())

    # 5. Работа с PostgreSQL
    print("\n--- Работа с PostgreSQL ---")
    db_config = {"dbname": "lombard", "user": "postgres", "password": "2568"}
    db_repo = ClientRepository(db_config)

    # Добавляем клиентов, только если таблица еще пустая (чтобы не упасть на дубликате паспорта)
    if db_repo.get_count() == 0:
        db_repo.add(c1)
        db_repo.add(c2)
        print("Добавили 2 клиентов в БД!")

    print("Всего клиентов в БД:", db_repo.get_count())
    print("Клиент с ID 1 из БД:", db_repo.get_by_id(1))
    print("Короткий список из БД:", db_repo.get_k_n_short_list(1, 5))