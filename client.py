# Временный реэкспорт для совместимости со старым app.py
from application.ports import Client_rep_base
from domain.client import Client, ClientShort
from infrastructure.client_repositories import (
    ClientMapper,
    ClientRepository,
    Client_rep_DB,
    Client_rep_DB_adapter,
    Client_rep_file,
    Client_rep_json,
    Client_rep_yaml,
    DBConnection,
)

__all__ = [
    "Client",
    "ClientShort",
    "ClientMapper",
    "ClientRepository",
    "Client_rep_base",
    "Client_rep_file",
    "Client_rep_json",
    "Client_rep_yaml",
    "Client_rep_DB",
    "Client_rep_DB_adapter",
    "DBConnection",
]