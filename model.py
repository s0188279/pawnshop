import math
from client import ClientRepository
from observer import Observable


class ClientModel(Observable):
    def __init__(self, repository: ClientRepository):
        super().__init__()
        self._repo = repository

    # Загружаем страницу краткого списка и уведомляем наблюдателей
    def load_page(self, page: int = 1, per_page: int = 5) -> None:
        total = self._repo.get_count()
        total_pages = max(1, math.ceil(total / per_page))
        page = max(1, min(page, total_pages))
        clients = self._repo.get_k_n_short_list(page, per_page)
        self.notify_observers({
            "event": "list_loaded",
            "clients": clients,
            "page": page,
            "total_pages": total_pages,
        })

    # Загружаем полную карточку клиента и уведомляем наблюдателей
    def load_client(self, client_id: int) -> None:
        client = self._repo.get_by_id(client_id)
        self.notify_observers({
            "event": "detail_loaded",
            "client": client,
        })