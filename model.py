import math
from client import Client, ClientRepository
from observer import Observable


class ClientModel(Observable):
    def __init__(self, repository: ClientRepository):
        super().__init__()
        self._repo = repository

    # Проверяет и нормализует параметры сортировки
    def normalize_sort(self, sort_by: str, sort_dir: str) -> tuple[str, str]:
        if sort_by not in ("client_id", "fio", "phone"):
            sort_by = "client_id"
        if sort_dir not in ("asc", "desc"):
            sort_dir = "asc"
        return sort_by, sort_dir

    # Загружает страницу краткого списка с сортировкой и уведомляет наблюдателей
    def load_page(
        self,
        page: int = 1,
        per_page: int = 5,
        sort_by: str = "client_id",
        sort_dir: str = "asc",
    ) -> None:
        sort_by, sort_dir = self.normalize_sort(sort_by, sort_dir)
        total = self._repo.get_count()
        total_pages = max(1, math.ceil(total / per_page))
        page = max(1, min(page, total_pages))
        clients = self._repo.get_k_n_short_list(
            page, per_page, sort_by=sort_by, sort_dir=sort_dir
        )
        self.notify_observers({
            "event": "list_loaded",
            "clients": clients,
            "page": page,
            "total_pages": total_pages,
            "sort_by": sort_by,
            "sort_dir": sort_dir,
        })

    # Загружает полную карточку клиента и уведомляет наблюдателей
    def load_client(self, client_id: int) -> None:
        client = self._repo.get_by_id(client_id)
        self.notify_observers({
            "event": "detail_loaded",
            "client": client,
        })

    # Возвращает клиента по ID для заполнения формы редактирования
    def get_client(self, client_id: int) -> Client | None:
        return self._repo.get_by_id(client_id)

    # Создает и сохраняет нового клиента с валидацией
    def add_client(self, data: dict) -> Client:
        client = Client(
            client_id=1,
            last_name=data.get("last_name", "").strip(),
            first_name=data.get("first_name", "").strip(),
            patronymic=data.get("patronymic", "").strip() or None,
            passport_series=data.get("passport_series", "").strip(),
            passport_number=data.get("passport_number", "").strip(),
            phone=data.get("phone", "").strip(),
            email=data.get("email", "").strip() or None,
        )
        return self._repo.add(client)

    # Обновляет данные клиента по ID с валидацией
    def update_client(self, client_id: int, data: dict) -> bool:
        client = Client(
            client_id=client_id,
            last_name=data.get("last_name", "").strip(),
            first_name=data.get("first_name", "").strip(),
            patronymic=data.get("patronymic", "").strip() or None,
            passport_series=data.get("passport_series", "").strip(),
            passport_number=data.get("passport_number", "").strip(),
            phone=data.get("phone", "").strip(),
            email=data.get("email", "").strip() or None,
        )
        return self._repo.replace_by_id(client_id, client)

    # Удаляет клиента по ID из хранилища
    def delete_client(self, client_id: int) -> bool:
        return self._repo.delete_by_id(client_id)