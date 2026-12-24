import re


# Проверяет, что значение — положительное целое число (и не bool)
def _validate_positive_int(value: int, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Поле «{field_name}» должно быть положительным целым числом")
    return value


# Полная сущность клиента с проверкой всех полей
class Client:
    _NAME_RE = r"^[A-Za-zА-Яа-яЁё\-]+$"
    _PHONE_RE = r"^(\+7|8)\d{10}$"
    _SERIES_RE = r"^\d{4}$"
    _NUMBER_RE = r"^\d{6}$"
    _EMAIL_RE = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    def __init__(self, *args, **kwargs):
        if len(args) == 1 and isinstance(args[0], dict):
            self._init_from_dict(args[0])
        elif len(args) == 1 and isinstance(args[0], str):
            self._init_from_string(args[0], sep=kwargs.get("sep", ";"))
        else:
            self._init_standard(*args, **kwargs)

    # Обычная инициализация из аргументов
    def _init_standard(
        self,
        client_id: int,
        last_name: str,
        first_name: str,
        patronymic: str | None = None,
        passport_series: str = "",
        passport_number: str = "",
        phone: str = "",
        email: str | None = None,
    ) -> None:
        self.client_id = client_id
        self.last_name = last_name
        self.first_name = first_name
        self.patronymic = patronymic
        self.passport_series = passport_series
        self.passport_number = passport_number
        self.phone = phone
        self.email = email

    # Инициализация из словаря
    def _init_from_dict(self, data: dict) -> None:
        self._init_standard(
            client_id=data["client_id"],
            last_name=data["last_name"],
            first_name=data["first_name"],
            patronymic=data.get("patronymic"),
            passport_series=data["passport_series"],
            passport_number=data["passport_number"],
            phone=data["phone"],
            email=data.get("email"),
        )

    # Инициализация из строки с разделителем
    def _init_from_string(self, str_data: str, sep: str = ";") -> None:
        parts = [p.strip() for p in str_data.split(sep)]
        if len(parts) < 7:
            raise ValueError("Недостаточно данных в строке для создания клиента")
        self._init_standard(
            client_id=int(parts[0]),
            last_name=parts[1],
            first_name=parts[2],
            patronymic=parts[3] or None,
            passport_series=parts[4],
            passport_number=parts[5],
            phone=parts[6],
            email=parts[7] or None if len(parts) > 7 else None,
        )

    # Общая проверка строки по регулярному выражению
    @staticmethod
    def _validate_regex(value: str, pattern: str, field_name: str) -> str:
        if not isinstance(value, str):
            raise ValueError(f"Поле «{field_name}» должно быть строкой")
        cleaned = value.strip()
        if not re.match(pattern, cleaned):
            raise ValueError(f"Некорректный формат поля «{field_name}»: {value}")
        return cleaned

    @staticmethod
    def validate_id(value: int) -> int:
        return _validate_positive_int(value, "ID клиента")

    @staticmethod
    def validate_name(value: str, field_name: str) -> str:
        return Client._validate_regex(value, Client._NAME_RE, field_name).capitalize()

    @staticmethod
    def validate_passport_series(value: str) -> str:
        return Client._validate_regex(value, Client._SERIES_RE, "Серия паспорта")

    @staticmethod
    def validate_passport_number(value: str) -> str:
        return Client._validate_regex(value, Client._NUMBER_RE, "Номер паспорта")

    @staticmethod
    def validate_phone(value: str) -> str:
        return Client._validate_regex(value, Client._PHONE_RE, "Телефон")

    @staticmethod
    def validate_email(value: str) -> str:
        return Client._validate_regex(value, Client._EMAIL_RE, "Email")

    @property
    def client_id(self) -> int:
        return self._client_id

    @client_id.setter
    def client_id(self, value: int) -> None:
        self._client_id = self.validate_id(value)

    @property
    def last_name(self) -> str:
        return self._last_name

    @last_name.setter
    def last_name(self, value: str) -> None:
        self._last_name = self.validate_name(value, "Фамилия")

    @property
    def first_name(self) -> str:
        return self._first_name

    @first_name.setter
    def first_name(self, value: str) -> None:
        self._first_name = self.validate_name(value, "Имя")

    @property
    def patronymic(self) -> str | None:
        return self._patronymic

    @patronymic.setter
    def patronymic(self, value: str | None) -> None:
        if value is None or (isinstance(value, str) and not value.strip()):
            self._patronymic = None
        else:
            self._patronymic = self.validate_name(value, "Отчество")

    @property
    def passport_series(self) -> str:
        return self._passport_series

    @passport_series.setter
    def passport_series(self, value: str) -> None:
        self._passport_series = self.validate_passport_series(value)

    @property
    def passport_number(self) -> str:
        return self._passport_number

    @passport_number.setter
    def passport_number(self, value: str) -> None:
        self._passport_number = self.validate_passport_number(value)

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = self.validate_phone(value)

    @property
    def email(self) -> str | None:
        return self._email

    @email.setter
    def email(self, value: str | None) -> None:
        if value is None or (isinstance(value, str) and not value.strip()):
            self._email = None
        else:
            self._email = self.validate_email(value)

    # Возвращает фамилию и инициалы клиента
    def get_initials(self) -> str:
        if self._patronymic:
            return f"{self._last_name} {self._first_name[0]}. {self._patronymic[0]}."
        return f"{self._last_name} {self._first_name[0]}."

    # Два клиента равны, если совпадают серия и номер паспорта
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Client):
            return False
        return (
            self._passport_series == other._passport_series
            and self._passport_number == other._passport_number
        )

    def __str__(self) -> str:
        return f"Клиент №{self._client_id}: {self.get_initials()} ({self._phone})"

    def __repr__(self) -> str:
        return (
            f"Client(id={self._client_id}, last_name={self._last_name!r}, "
            f"phone={self._phone!r})"
        )


# Краткое представление клиента для таблиц (только чтение)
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

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ClientShort):
            return False
        return self._client_id == other._client_id and self._phone == other._phone

    def __str__(self) -> str:
        return f"№{self._client_id} {self._initials} ({self._phone})"

    def __repr__(self) -> str:
        return (
            f"ClientShort(id={self._client_id}, initials={self._initials!r}, "
            f"phone={self._phone!r})"
        )