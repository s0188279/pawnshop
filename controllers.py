from model import ClientModel
from views import DetailView, MainView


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