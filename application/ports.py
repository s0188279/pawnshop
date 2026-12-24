from abc import ABC, abstractmethod
from typing import Protocol

from domain.client import Client, ClientShort
from domain.entities import Category, Contract, Pledge


# Общий контракт хранилища клиентов (из ЛР2)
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


# Порт хранилища категорий (структурный контракт через Protocol)
class CategoryRepository(Protocol):
    def get_by_id(self, category_id: int) -> Category | None: ...
    def get_all(self) -> list[Category]: ...
    def add(self, category: Category) -> Category: ...
    def replace_by_id(self, category_id: int, new_category: Category) -> bool: ...
    def delete_by_id(self, category_id: int) -> bool: ...


# Порт хранилища предметов залога
class PledgeRepository(Protocol):
    def get_by_id(self, pledge_id: int) -> Pledge | None: ...
    def get_all(self) -> list[Pledge]: ...
    def exists_by_category(self, category_id: int) -> bool: ...
    def add(self, pledge: Pledge) -> Pledge: ...
    def replace_by_id(self, pledge_id: int, new_pledge: Pledge) -> bool: ...
    def delete_by_id(self, pledge_id: int) -> bool: ...


# Порт хранилища договоров займа
class ContractRepository(Protocol):
    def get_by_id(self, contract_id: int) -> Contract | None: ...
    def get_all(self) -> list[Contract]: ...
    def find_by_pledge_id(self, pledge_id: int) -> Contract | None: ...
    def exists_by_client(self, client_id: int) -> bool: ...
    def add(self, contract: Contract) -> Contract: ...
    def replace_by_id(self, contract_id: int, new_contract: Contract) -> bool: ...
    def delete_by_id(self, contract_id: int) -> bool: ...