from abc import ABC, abstractmethod

from domain.client import Client, ClientShort


# Общий контракт хранилища клиентов (порт прикладного слоя)
class Client_rep_base(ABC):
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