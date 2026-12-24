import math
from datetime import date, timedelta
from urllib.parse import urlencode

from application.dto import CreatePledgeRequest, IssueContractRequest
from application.ports import (
    CategoryRepository,
    Client_rep_base,
    ContractRepository,
    PledgeRepository,
)
from application.use_cases import (
    CreatePledgeUseCase,
    DeleteCategoryUseCase,
    DeleteClientUseCase,
    DeletePledgeUseCase,
    IssueContractUseCase,
    MarkOverdueContractsUseCase,
    RedeemContractUseCase,
)
from domain.client import Client
from domain.entities import Category, LoanPolicy, Pledge
from observer import Observable
from presentation.views import (
    CategoriesView,
    ContractsView,
    DetailView,
    EntityFormView,
    MainView,
    PledgesView,
)


# Строит URL для редиректа с безопасным кодированием кириллицы
def _build_url(path: str, **params) -> str:
    clean = {k: v for k, v in params.items() if v is not None and v != ""}
    return f"{path}?{urlencode(clean)}" if clean else path


# Модель клиентов с рассылкой событий подписчикам (Observer)
class ClientModel(Observable):
    _ALLOWED_SORT = ("client_id", "fio", "phone")
    _ALLOWED_DIR = ("asc", "desc")

    def __init__(self, repo: Client_rep_base):
        super().__init__()
        self._repo = repo

    # Проверяет параметры сортировки по белому списку
    def normalize_sort(self, sort_by: str, sort_dir: str) -> tuple[str, str]:
        safe_col = sort_by if sort_by in self._ALLOWED_SORT else "client_id"
        safe_dir = sort_dir if sort_dir in self._ALLOWED_DIR else "asc"
        return safe_col, safe_dir

    # Загружает страницу клиентов и уведомляет наблюдателей
    def load_page(
        self,
        page: int = 1,
        page_size: int = 5,
        sort_by: str = "client_id",
        sort_dir: str = "asc",
        error: str | None = None,
    ) -> None:
        safe_col, safe_dir = self.normalize_sort(sort_by, sort_dir)
        total_count = self._repo.get_count()
        total_pages = max(1, math.ceil(total_count / page_size))
        safe_page = max(1, min(page, total_pages))
        items = self._repo.get_k_n_short_list(safe_page, page_size, safe_col, safe_dir)
        self.notify_observers(
            {
                "event": "list_loaded",
                "items": items,
                "page": safe_page,
                "total_pages": total_pages,
                "total_count": total_count,
                "sort_by": safe_col,
                "sort_dir": safe_dir,
                "error": error,
            }
        )

    # Загружает карточку клиента и уведомляет наблюдателей
    def load_client(self, client_id: int) -> None:
        self.notify_observers(
            {"event": "detail_loaded", "client": self._repo.get_by_id(client_id)}
        )

    # Тихо возвращает клиента без уведомления наблюдателей (для формы редактирования)
    def get_client(self, client_id: int) -> Client | None:
        return self._repo.get_by_id(client_id)

    def add_client(self, data: dict) -> Client:
        client = Client(
            client_id=1,
            last_name=data.get("last_name", ""),
            first_name=data.get("first_name", ""),
            patronymic=data.get("patronymic") or None,
            passport_series=data.get("passport_series", ""),
            passport_number=data.get("passport_number", ""),
            phone=data.get("phone", ""),
            email=data.get("email") or None,
        )
        return self._repo.add(client)

    def update_client(self, client_id: int, data: dict) -> bool:
        if self._repo.get_by_id(client_id) is None:
            raise ValueError("Клиент не найден")
        client = Client(
            client_id=client_id,
            last_name=data.get("last_name", ""),
            first_name=data.get("first_name", ""),
            patronymic=data.get("patronymic") or None,
            passport_series=data.get("passport_series", ""),
            passport_number=data.get("passport_number", ""),
            phone=data.get("phone", ""),
            email=data.get("email") or None,
        )
        return self._repo.replace_by_id(client_id, client)


# Собирает описание полей для формы клиента
def _client_fields(values: dict) -> list[dict]:
    return [
        {"name": "last_name", "label": "Фамилия", "value": values.get("last_name", ""), "required": True},
        {"name": "first_name", "label": "Имя", "value": values.get("first_name", ""), "required": True},
        {"name": "patronymic", "label": "Отчество", "value": values.get("patronymic", "")},
        {"name": "passport_series", "label": "Серия паспорта (4 цифры)", "value": values.get("passport_series", ""), "required": True},
        {"name": "passport_number", "label": "Номер паспорта (6 цифр)", "value": values.get("passport_number", ""), "required": True},
        {"name": "phone", "label": "Телефон (+7... или 8...)", "value": values.get("phone", ""), "required": True},
        {"name": "email", "label": "Email", "value": values.get("email", "")},
    ]


# Контроллер главной таблицы клиентов, карточки и удаления
class MainController:
    def __init__(
        self,
        model: ClientModel,
        main_view: MainView,
        detail_view: DetailView,
        delete_client_uc: DeleteClientUseCase,
    ):
        self._model = model
        self._main_view = main_view
        self._detail_view = detail_view
        self._delete_client_uc = delete_client_uc
        # Подписываем экраны на рассылку модели
        self._model.add_observer(self._main_view)
        self._model.add_observer(self._detail_view)

    def show_main_page(
        self, page: int = 1, sort_by: str = "client_id", sort_dir: str = "asc", error: str | None = None
    ) -> str:
        self._model.load_page(page, page_size=5, sort_by=sort_by, sort_dir=sort_dir, error=error)
        return self._main_view.html

    def show_client_detail(self, client_id: int) -> str:
        self._model.load_client(client_id)
        return self._detail_view.html

    def delete_client(self, client_id: int, page: int, sort_by: str, sort_dir: str) -> str:
        safe_col, safe_dir = self._model.normalize_sort(sort_by, sort_dir)
        error = None
        try:
            self._delete_client_uc.execute(client_id)
        except ValueError as exc:
            error = str(exc)
        return _build_url("/", page=page, sort=safe_col, dir=safe_dir, error=error)


# Контроллер добавления клиента
class AddClientController:
    def __init__(self, model: ClientModel, form_view: EntityFormView):
        self._model = model
        self._form_view = form_view

    def show_form(self) -> str:
        return self._form_view.render("Новый клиент", "/add", "Добавить", _client_fields({}))

    def submit_form(self, form_data: dict) -> str:
        try:
            self._model.add_client(form_data)
            return self._form_view.render_success("Клиент добавлен")
        except ValueError as exc:
            return self._form_view.render(
                "Новый клиент", "/add", "Добавить", _client_fields(form_data), error=str(exc)
            )


# Контроллер редактирования клиента
class EditClientController:
    def __init__(self, model: ClientModel, form_view: EntityFormView):
        self._model = model
        self._form_view = form_view

    def show_form(self, client_id: int) -> str:
        client = self._model.get_client(client_id)
        if client is None:
            return self._form_view.render(
                "Редактирование клиента", "/edit", "Сохранить", [], error="Клиент не найден", can_submit=False
            )
        values = {
            "last_name": client.last_name,
            "first_name": client.first_name,
            "patronymic": client.patronymic or "",
            "passport_series": client.passport_series,
            "passport_number": client.passport_number,
            "phone": client.phone,
            "email": client.email or "",
        }
        return self._form_view.render(
            f"Редактирование клиента №{client_id}",
            "/edit",
            "Сохранить",
            _client_fields(values),
            hidden={"client_id": client_id},
        )

    def submit_form(self, client_id: int, form_data: dict) -> str:
        try:
            self._model.update_client(client_id, form_data)
            return self._form_view.render_success("Данные клиента обновлены")
        except ValueError as exc:
            return self._form_view.render(
                f"Редактирование клиента №{client_id}",
                "/edit",
                "Сохранить",
                _client_fields(form_data),
                hidden={"client_id": client_id},
                error=str(exc),
            )


# Контроллер категорий имущества
class CategoryController:
    def __init__(
        self,
        categories: CategoryRepository,
        delete_category_uc: DeleteCategoryUseCase,
        list_view: CategoriesView,
        form_view: EntityFormView,
    ):
        self._categories = categories
        self._delete_category_uc = delete_category_uc
        self._list_view = list_view
        self._form_view = form_view

    @staticmethod
    def _fields(values: dict) -> list[dict]:
        return [
            {"name": "name", "label": "Название", "value": values.get("name", ""), "required": True},
            {"name": "description", "label": "Описание", "type": "textarea", "value": values.get("description", "")},
        ]

    def show_list(self, error: str | None = None) -> str:
        return self._list_view.render(self._categories.get_all(), error=error)

    def show_add_form(self) -> str:
        return self._form_view.render("Новая категория", "/categories/add", "Добавить", self._fields({}))

    def submit_add(self, form_data: dict) -> str:
        try:
            category = Category(1, form_data.get("name", ""), form_data.get("description") or None)
            self._categories.add(category)
            return self._form_view.render_success("Категория добавлена")
        except ValueError as exc:
            return self._form_view.render(
                "Новая категория", "/categories/add", "Добавить", self._fields(form_data), error=str(exc)
            )

    def show_edit_form(self, category_id: int) -> str:
        category = self._categories.get_by_id(category_id)
        if category is None:
            return self._form_view.render(
                "Редактирование категории", "/categories/edit", "Сохранить", [], error="Категория не найдена", can_submit=False
            )
        values = {"name": category.name, "description": category.description or ""}
        return self._form_view.render(
            f"Категория №{category_id}",
            "/categories/edit",
            "Сохранить",
            self._fields(values),
            hidden={"category_id": category_id},
        )

    def submit_edit(self, category_id: int, form_data: dict) -> str:
        try:
            if self._categories.get_by_id(category_id) is None:
                raise ValueError("Категория не найдена")
            updated = Category(category_id, form_data.get("name", ""), form_data.get("description") or None)
            self._categories.replace_by_id(category_id, updated)
            return self._form_view.render_success("Категория обновлена")
        except ValueError as exc:
            return self._form_view.render(
                f"Категория №{category_id}",
                "/categories/edit",
                "Сохранить",
                self._fields(form_data),
                hidden={"category_id": category_id},
                error=str(exc),
            )

    def delete(self, category_id: int) -> str:
        error = None
        try:
            self._delete_category_uc.execute(category_id)
        except ValueError as exc:
            error = str(exc)
        return _build_url("/categories", error=error)


# Контроллер предметов залога
class PledgeController:
    def __init__(
        self,
        categories: CategoryRepository,
        pledges: PledgeRepository,
        contracts: ContractRepository,
        create_pledge_uc: CreatePledgeUseCase,
        delete_pledge_uc: DeletePledgeUseCase,
        list_view: PledgesView,
        form_view: EntityFormView,
    ):
        self._categories = categories
        self._pledges = pledges
        self._contracts = contracts
        self._create_pledge_uc = create_pledge_uc
        self._delete_pledge_uc = delete_pledge_uc
        self._list_view = list_view
        self._form_view = form_view

    def _fields(self, values: dict) -> list[dict]:
        cat_options = [(c.category_id, c.name) for c in self._categories.get_all()]
        return [
            {"name": "category_id", "label": "Категория", "type": "select", "value": values.get("category_id", ""), "options": cat_options, "required": True},
            {"name": "name", "label": "Название вещи", "value": values.get("name", ""), "required": True},
            {"name": "estimated_value", "label": "Оценочная стоимость (руб.)", "type": "number", "step": "0.01", "value": values.get("estimated_value", ""), "required": True},
            {"name": "condition_notes", "label": "Состояние / заметки", "type": "textarea", "value": values.get("condition_notes", "")},
        ]

    def show_list(self, error: str | None = None) -> str:
        rows = []
        for pledge in self._pledges.get_all():
            cat = self._categories.get_by_id(pledge.category_id)
            contract = self._contracts.find_by_pledge_id(pledge.pledge_id)
            rows.append(
                {
                    "pledge": pledge,
                    "category_name": cat.name if cat else f"Категория №{pledge.category_id}",
                    "contract_id": contract.contract_id if contract else None,
                }
            )
        return self._list_view.render(rows, error=error)

    def show_add_form(self) -> str:
        if not self._categories.get_all():
            return self._form_view.render(
                "Новый залог", "/pledges/add", "Добавить", [], error="Сначала добавьте хотя бы одну категорию.", can_submit=False
            )
        return self._form_view.render("Новый залог", "/pledges/add", "Добавить", self._fields({}))

    def submit_add(self, form_data: dict) -> str:
        try:
            req = CreatePledgeRequest(
                category_id=int(form_data.get("category_id", "0")),
                name=form_data.get("name", ""),
                estimated_value=form_data.get("estimated_value", ""),
                condition_notes=form_data.get("condition_notes", ""),
            )
            self._create_pledge_uc.execute(req)
            return self._form_view.render_success("Залог добавлен")
        except ValueError as exc:
            return self._form_view.render(
                "Новый залог", "/pledges/add", "Добавить", self._fields(form_data), error=str(exc)
            )

    def show_edit_form(self, pledge_id: int) -> str:
        pledge = self._pledges.get_by_id(pledge_id)
        if pledge is None:
            return self._form_view.render(
                "Редактирование залога", "/pledges/edit", "Сохранить", [], error="Залог не найден", can_submit=False
            )
        values = {
            "category_id": pledge.category_id,
            "name": pledge.name,
            "estimated_value": str(pledge.estimated_value),
            "condition_notes": pledge.condition_notes or "",
        }
        return self._form_view.render(
            f"Залог №{pledge_id}",
            "/pledges/edit",
            "Сохранить",
            self._fields(values),
            hidden={"pledge_id": pledge_id},
        )

    def submit_edit(self, pledge_id: int, form_data: dict) -> str:
        try:
            if self._pledges.get_by_id(pledge_id) is None:
                raise ValueError("Залог не найден")
            category_id = int(form_data.get("category_id", "0"))
            if self._categories.get_by_id(category_id) is None:
                raise ValueError("Выбранная категория не найдена")
            updated = Pledge(
                pledge_id=pledge_id,
                category_id=category_id,
                name=form_data.get("name", ""),
                estimated_value=form_data.get("estimated_value", ""),
                condition_notes=form_data.get("condition_notes") or None,
            )
            existing_contract = self._contracts.find_by_pledge_id(pledge_id)
            if existing_contract is not None:
                LoanPolicy.validate_loan(updated, existing_contract.loan_amount)
            self._pledges.replace_by_id(pledge_id, updated)
            return self._form_view.render_success("Залог обновлён")
        except ValueError as exc:
            return self._form_view.render(
                f"Залог №{pledge_id}",
                "/pledges/edit",
                "Сохранить",
                self._fields(form_data),
                hidden={"pledge_id": pledge_id},
                error=str(exc),
            )

    def delete(self, pledge_id: int) -> str:
        error = None
        try:
            self._delete_pledge_uc.execute(pledge_id)
        except ValueError as exc:
            error = str(exc)
        return _build_url("/pledges", error=error)


# Контроллер договоров займа
class ContractController:
    def __init__(
        self,
        clients: Client_rep_base,
        pledges: PledgeRepository,
        contracts: ContractRepository,
        issue_contract_uc: IssueContractUseCase,
        redeem_contract_uc: RedeemContractUseCase,
        mark_overdue_uc: MarkOverdueContractsUseCase,
        list_view: ContractsView,
        form_view: EntityFormView,
    ):
        self._clients = clients
        self._pledges = pledges
        self._contracts = contracts
        self._issue_contract_uc = issue_contract_uc
        self._redeem_contract_uc = redeem_contract_uc
        self._mark_overdue_uc = mark_overdue_uc
        self._list_view = list_view
        self._form_view = form_view

    def _fields(self, values: dict) -> list[dict]:
        total_clients = self._clients.get_count()
        short_clients = self._clients.get_k_n_short_list(1, max(1, total_clients), "fio", "asc")
        client_options = [(c.client_id, f"№{c.client_id} {c.initials}") for c in short_clients]
        free_pledges = [
            p for p in self._pledges.get_all() if self._contracts.find_by_pledge_id(p.pledge_id) is None
        ]
        pledge_options = [(p.pledge_id, f"№{p.pledge_id} {p.name} (до {p.estimated_value} руб.)") for p in free_pledges]
        today = date.today()
        return [
            {"name": "client_id", "label": "Клиент", "type": "select", "value": values.get("client_id", ""), "options": client_options, "required": True},
            {"name": "pledge_id", "label": "Свободный залог", "type": "select", "value": values.get("pledge_id", ""), "options": pledge_options, "required": True},
            {"name": "loan_amount", "label": "Сумма займа (руб.)", "type": "number", "step": "0.01", "value": values.get("loan_amount", ""), "required": True},
            {"name": "daily_rate", "label": "Дневная ставка (%)", "type": "number", "step": "0.01", "value": values.get("daily_rate", "1.00"), "required": True},
            {"name": "issue_date", "label": "Дата выдачи", "type": "date", "value": values.get("issue_date", today.isoformat()), "required": True},
            {"name": "due_date", "label": "Срок возврата", "type": "date", "value": values.get("due_date", (today + timedelta(days=30)).isoformat()), "required": True},
        ]

    def show_list(self, error: str | None = None, notice: str | None = None) -> str:
        today = date.today()
        rows = []
        for contract in self._contracts.get_all():
            client = self._clients.get_by_id(contract.client_id)
            pledge = self._pledges.get_by_id(contract.pledge_id)
            rows.append(
                {
                    "contract": contract,
                    "client_name": client.get_initials() if client else f"Клиент №{contract.client_id}",
                    "pledge_name": pledge.name if pledge else f"Залог №{contract.pledge_id}",
                    "debt": contract.calculate_debt(today),
                }
            )
        return self._list_view.render(rows, error=error, notice=notice)

    def show_add_form(self) -> str:
        has_clients = self._clients.get_count() > 0
        has_free_pledges = any(
            self._contracts.find_by_pledge_id(p.pledge_id) is None for p in self._pledges.get_all()
        )
        if not has_clients or not has_free_pledges:
            return self._form_view.render(
                "Новый договор",
                "/contracts/add",
                "Оформить",
                [],
                error="Для оформления договора нужен хотя бы один клиент и один свободный залог.",
                can_submit=False,
            )
        return self._form_view.render("Новый договор займа", "/contracts/add", "Оформить", self._fields({}))

    def submit_add(self, form_data: dict) -> str:
        try:
            req = IssueContractRequest(
                client_id=int(form_data.get("client_id", "0")),
                pledge_id=int(form_data.get("pledge_id", "0")),
                loan_amount=form_data.get("loan_amount", ""),
                daily_rate=form_data.get("daily_rate", ""),
                issue_date=form_data.get("issue_date", ""),
                due_date=form_data.get("due_date", ""),
            )
            created = self._issue_contract_uc.execute(req)
            return self._form_view.render_success(f"Договор №{created.contract_id} оформлен")
        except ValueError as exc:
            return self._form_view.render(
                "Новый договор займа", "/contracts/add", "Оформить", self._fields(form_data), error=str(exc)
            )

    def redeem(self, contract_id: int) -> str:
        try:
            result = self._redeem_contract_uc.execute(contract_id)
            return _build_url(
                "/contracts",
                notice=f"Договор №{result.contract_id} выкуплен. К оплате: {result.total_paid} руб.",
            )
        except ValueError as exc:
            return _build_url("/contracts", error=str(exc))

    def mark_overdue(self) -> str:
        count = self._mark_overdue_uc.execute()
        return _build_url("/contracts", notice=f"Помечено просроченных договоров: {count}")

    def delete(self, contract_id: int) -> str:
        self._contracts.delete_by_id(contract_id)
        return _build_url("/contracts", notice=f"Договор №{contract_id} удалён")