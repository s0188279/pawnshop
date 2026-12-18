from model import ClientModel
from views import ClientFormView, DetailView, MainView


class MainController:
    def __init__(self, model: ClientModel, main_view: MainView, detail_view: DetailView):
        self._model = model
        self._main_view = main_view
        self._detail_view = detail_view
        # Подписывает оба окна на модель
        self._model.add_observer(self._main_view)
        self._model.add_observer(self._detail_view)

    # Показывает главную страницу со списком и сортировкой
    def show_main_page(
        self, page: int = 1, sort_by: str = "client_id", sort_dir: str = "asc"
    ) -> str:
        self._model.load_page(page=page, sort_by=sort_by, sort_dir=sort_dir)
        return self._main_view.html

    # Показывает полную информацию о клиенте
    def show_client_detail(self, client_id: int) -> str:
        self._model.load_client(client_id)
        return self._detail_view.html

    # Удаляет клиента и возвращает адрес текущей страницы с сохранением сортировки
    def delete_client(
        self,
        client_id: int,
        page: int = 1,
        sort_by: str = "client_id",
        sort_dir: str = "asc",
    ) -> str:
        self._model.delete_client(client_id)
        sort_by, sort_dir = self._model.normalize_sort(sort_by, sort_dir)
        return f"/?page={page}&sort={sort_by}&dir={sort_dir}"


class AddClientController:
    def __init__(self, model: ClientModel, view: ClientFormView):
        self._model = model
        self._view = view

    # Передает параметры формы добавления в общее окно
    def _render_form(self, values: dict, error: str | None = None) -> str:
        return self._view.render(
            title="Новый клиент",
            action="/add",
            button_text="Сохранить",
            button_class="btn-green",
            values=values,
            error=error,
        )

    # Показывает пустую форму добавления
    def show_form(self) -> str:
        empty_values = {
            "last_name": "",
            "first_name": "",
            "patronymic": "",
            "passport_series": "",
            "passport_number": "",
            "phone": "",
            "email": "",
        }
        return self._render_form(empty_values)

    # Валидирует и сохраняет нового клиента
    def submit_form(self, form_data: dict) -> str:
        try:
            self._model.add_client(form_data)
            return self._view.render_success()
        except ValueError as e:
            return self._render_form(form_data, error=str(e))


class EditClientController:
    def __init__(self, model: ClientModel, view: ClientFormView):
        self._model = model
        self._view = view

    # Передает параметры формы редактирования в общее окно
    def _render_form(self, client_id: int, values: dict, error: str | None = None) -> str:
        return self._view.render(
            title=f"Редактирование клиента #{client_id}",
            action="/edit",
            button_text="Сохранить изменения",
            button_class="btn-edit",
            values=values,
            client_id=client_id,
            error=error,
        )

    # Загружает клиента и показывает заполненную форму
    def show_form(self, client_id: int) -> str:
        client = self._model.get_client(client_id)
        if client is None:
            return self._view.render_not_found()

        values = {
            "last_name": client.last_name,
            "first_name": client.first_name,
            "patronymic": client.patronymic or "",
            "passport_series": client.passport_series,
            "passport_number": client.passport_number,
            "phone": client.phone,
            "email": client.email or "",
        }
        return self._render_form(client_id, values)

    # Валидирует и сохраняет изменения клиента
    def submit_form(self, client_id: int, form_data: dict) -> str:
        try:
            updated = self._model.update_client(client_id, form_data)
            if not updated:
                return self._view.render_not_found()
            return self._view.render_success()
        except ValueError as e:
            return self._render_form(client_id, form_data, error=str(e))