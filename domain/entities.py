from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum


# Проверяет, что ID — положительное целое число (и не bool)
def _validate_id(value: int, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Поле «{field_name}» должно быть положительным целым числом")
    return value


# Проверяет обязательную строку и её максимальную длину
def _validate_text(value: str, field_name: str, max_len: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"Поле «{field_name}» должно быть строкой")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"Поле «{field_name}» не может быть пустым")
    if len(cleaned) > max_len:
        raise ValueError(f"Поле «{field_name}» не может быть длиннее {max_len} символов")
    return cleaned


# Чистит необязательную строку и превращает пустую в None
def _validate_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Текстовое поле должно быть строкой")
    return value.strip() or None


# Проверяет денежное значение или процент и округляет до 2 знаков
def _validate_money(
    value: Decimal | int | float | str,
    field_name: str,
    allow_zero: bool = False,
    max_value: Decimal = Decimal("100000000.00"),
) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"Поле «{field_name}» должно быть числом")
    try:
        normalized = str(value).strip().replace(",", ".")
        amount = Decimal(normalized)
    except (InvalidOperation, ValueError):
        raise ValueError(f"Поле «{field_name}» должно быть числом")
    if not amount.is_finite():
        raise ValueError(f"Поле «{field_name}» должно быть конечным числом")
    amount = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if allow_zero and amount < 0:
        raise ValueError(f"Поле «{field_name}» не может быть отрицательным")
    if not allow_zero and amount <= 0:
        raise ValueError(f"Поле «{field_name}» должно быть больше нуля")
    if amount >= max_value:
        raise ValueError(f"Поле «{field_name}» превышает допустимый предел")
    return amount


# Приводит дату к объекту date из строки ГГГГ-ММ-ДД или date
def _parse_date(value: date | str, field_name: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise ValueError(f"Поле «{field_name}» должно быть датой в формате ГГГГ-ММ-ДД")


# Допустимые статусы договора залога
class ContractStatus(str, Enum):
    ACTIVE = "active"
    REDEEMED = "redeemed"
    OVERDUE = "overdue"


# Категория залогового имущества (золото, техника и т.д.)
class Category:
    def __init__(self, category_id: int, name: str, description: str | None = None):
        self.category_id = category_id
        self.name = name
        self.description = description

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        self._category_id = _validate_id(value, "ID категории")

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = _validate_text(value, "Название категории", 100)

    @property
    def description(self) -> str | None:
        return self._description

    @description.setter
    def description(self, value: str | None) -> None:
        self._description = _validate_optional_text(value)

    # Две категории считаются одинаковыми, если совпадают названия
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Category):
            return False
        return self._name.lower() == other._name.lower()

    def __str__(self) -> str:
        return f"Категория №{self._category_id}: {self._name}"

    def __repr__(self) -> str:
        return f"Category(id={self._category_id}, name={self._name!r})"


# Предмет залога, привязанный к категории
class Pledge:
    def __init__(
        self,
        pledge_id: int,
        category_id: int,
        name: str,
        estimated_value: Decimal | int | float | str,
        condition_notes: str | None = None,
    ):
        self.pledge_id = pledge_id
        self.category_id = category_id
        self.name = name
        self.estimated_value = estimated_value
        self.condition_notes = condition_notes

    @property
    def pledge_id(self) -> int:
        return self._pledge_id

    @pledge_id.setter
    def pledge_id(self, value: int) -> None:
        self._pledge_id = _validate_id(value, "ID залога")

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        self._category_id = _validate_id(value, "ID категории")

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = _validate_text(value, "Название залога", 150)

    @property
    def estimated_value(self) -> Decimal:
        return self._estimated_value

    @estimated_value.setter
    def estimated_value(self, value: Decimal | int | float | str) -> None:
        # Ограничение decimal(10, 2) из ER-диаграммы
        self._estimated_value = _validate_money(
            value, "Оценочная стоимость", allow_zero=False, max_value=Decimal("100000000.00")
        )

    @property
    def condition_notes(self) -> str | None:
        return self._condition_notes

    @condition_notes.setter
    def condition_notes(self, value: str | None) -> None:
        self._condition_notes = _validate_optional_text(value)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Pledge):
            return False
        return self._pledge_id == other._pledge_id

    def __str__(self) -> str:
        return f"Залог №{self._pledge_id}: {self._name} ({self._estimated_value} руб.)"

    def __repr__(self) -> str:
        return f"Pledge(id={self._pledge_id}, name={self._name!r}, value={self._estimated_value})"


# Договор займа под залог (связь 1:1 с залогом и N:1 с клиентом)
class Contract:
    def __init__(
        self,
        contract_id: int,
        client_id: int,
        pledge_id: int,
        loan_amount: Decimal | int | float | str,
        daily_rate: Decimal | int | float | str,
        issue_date: date | str,
        due_date: date | str,
        status: ContractStatus | str = ContractStatus.ACTIVE,
    ):
        self.contract_id = contract_id
        self.client_id = client_id
        self.pledge_id = pledge_id
        self.loan_amount = loan_amount
        self.daily_rate = daily_rate
        parsed_issue = _parse_date(issue_date, "Дата выдачи")
        parsed_due = _parse_date(due_date, "Дата возврата")
        if parsed_due < parsed_issue:
            raise ValueError("Дата возврата не может быть раньше даты выдачи")
        self._issue_date = parsed_issue
        self._due_date = parsed_due
        self._status = self._parse_status(status)

    # Проверяет и переводит статус в перечисление ContractStatus
    @staticmethod
    def _parse_status(value: ContractStatus | str) -> ContractStatus:
        if isinstance(value, ContractStatus):
            return value
        try:
            return ContractStatus(str(value).strip().lower())
        except ValueError:
            raise ValueError("Некорректный статус договора")

    @property
    def contract_id(self) -> int:
        return self._contract_id

    @contract_id.setter
    def contract_id(self, value: int) -> None:
        self._contract_id = _validate_id(value, "ID договора")

    @property
    def client_id(self) -> int:
        return self._client_id

    @client_id.setter
    def client_id(self, value: int) -> None:
        self._client_id = _validate_id(value, "ID клиента")

    @property
    def pledge_id(self) -> int:
        return self._pledge_id

    @pledge_id.setter
    def pledge_id(self, value: int) -> None:
        self._pledge_id = _validate_id(value, "ID залога")

    @property
    def loan_amount(self) -> Decimal:
        return self._loan_amount

    @loan_amount.setter
    def loan_amount(self, value: Decimal | int | float | str) -> None:
        # Ограничение decimal(10, 2) из ER-диаграммы
        self._loan_amount = _validate_money(
            value, "Сумма займа", allow_zero=False, max_value=Decimal("100000000.00")
        )

    @property
    def daily_rate(self) -> Decimal:
        return self._daily_rate

    @daily_rate.setter
    def daily_rate(self, value: Decimal | int | float | str) -> None:
        # Ограничение decimal(4, 2) из ER-диаграммы (до 99.99% в день)
        self._daily_rate = _validate_money(
            value, "Дневная ставка (%)", allow_zero=True, max_value=Decimal("100.00")
        )

    @property
    def issue_date(self) -> date:
        return self._issue_date

    @issue_date.setter
    def issue_date(self, value: date | str) -> None:
        parsed = _parse_date(value, "Дата выдачи")
        if parsed > self._due_date:
            raise ValueError("Дата выдачи не может быть позже даты возврата")
        self._issue_date = parsed

    @property
    def due_date(self) -> date:
        return self._due_date

    @due_date.setter
    def due_date(self, value: date | str) -> None:
        parsed = _parse_date(value, "Дата возврата")
        if parsed < self._issue_date:
            raise ValueError("Дата возврата не может быть раньше даты выдачи")
        self._due_date = parsed

    @property
    def status(self) -> ContractStatus:
        return self._status

    # Считает итоговую сумму выкупа (тело займа + проценты за прошедшие дни)
    def calculate_debt(self, on_date: date | str) -> Decimal:
        target = _parse_date(on_date, "Дата расчёта")
        days = max(0, (target - self._issue_date).days)
        interest = self._loan_amount * (self._daily_rate / Decimal("100")) * days
        return (self._loan_amount + interest).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Переводит договор в статус «Выкуплен» и возвращает сумму к оплате
    def redeem(self, on_date: date | str) -> Decimal:
        if self._status == ContractStatus.REDEEMED:
            raise ValueError("Договор уже выкуплен")
        total = self.calculate_debt(on_date)
        self._status = ContractStatus.REDEEMED
        return total

    # Помечает активный договор просроченным, если срок возврата уже прошёл
    def mark_overdue(self, today: date | str) -> bool:
        current = _parse_date(today, "Текущая дата")
        if self._status == ContractStatus.ACTIVE and current > self._due_date:
            self._status = ContractStatus.OVERDUE
            return True
        return False

    # Сравнение по pledge_id защищает правило 1:1 между залогом и договором
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Contract):
            return False
        return self._pledge_id == other._pledge_id

    def __str__(self) -> str:
        return f"Договор №{self._contract_id} ({self._loan_amount} руб., {self._status.value})"

    def __repr__(self) -> str:
        return (
            f"Contract(id={self._contract_id}, client_id={self._client_id}, "
            f"pledge_id={self._pledge_id}, status={self._status.value!r})"
        )


# Доменный сервис: правило на стыке двух сущностей (сумма займа vs оценка залога)
class LoanPolicy:
    # Проверяет, что выдаваемый займ не превышает оценочную стоимость вещи
    @staticmethod
    def validate_loan(pledge: Pledge, loan_amount: Decimal) -> None:
        if loan_amount > pledge.estimated_value:
            raise ValueError(
                f"Сумма займа ({loan_amount} руб.) не может превышать "
                f"оценочную стоимость залога ({pledge.estimated_value} руб.)"
            )