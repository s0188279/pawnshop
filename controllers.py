from model import ClientModel
from views import AddClientView, DetailView, EditClientView, MainView


class MainController:
    def __init__(self, model: ClientModel, main_view: MainView, detail_view: DetailView):
        self._model = model
        self._main_view = main_view
        self._detail_view = detail_view
        # Подписываем оба окна на модель
        self._model.add_observer(self._main_view)
        self._model.add_observer(self._detail_view)

    # Показываем главную страницу со списком
    def show_main_page(self, page: int = 1) -> str:
        self._model.load_page(page=page)
        return self._main_view.html

    # Показываем полную информацию о клиенте
    def show_client_detail(self, client_id: int) -> str:
        self._model.load_client(client_id)
        return self._detail_view.html


class AddClientController:
    def __init__(self, model: ClientModel, view: AddClientView):
        self._model = model
        self._view = view

    # Показываем пустую форму добавления
    def show_form(self) -> str:
        return self._view.render()

    # Валидируем и сохраняем нового клиента
    def submit_form(self, form_data: dict) -> str:
        try:
            self._model.add_client(form_data)
            return self._view.render_success()
        except ValueError as e:
            return self._view.render(error=str(e), values=form_data)


class EditClientController:
    def __init__(self, model: ClientModel, view: EditClientView):
        self._model = model
        self._view = view

    # Загружаем клиента и показываем заполненную форму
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
        return self._view.render(client_id, values=values)

    # Валидируем и сохраняем изменения клиента
    def submit_form(self, client_id: int, form_data: dict) -> str:
        try:
            updated = self._model.update_client(client_id, form_data)
            if not updated:
                return self._view.render_not_found()
            return self._view.render_success()
        except ValueError as e:
            return self._view.render(client_id, values=form_data, error=str(e))