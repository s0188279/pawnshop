from http.server import ThreadingHTTPServer

from application.use_cases import (
    CreatePledgeUseCase,
    DeleteCategoryUseCase,
    DeleteClientUseCase,
    DeletePledgeUseCase,
    IssueContractUseCase,
    MarkOverdueContractsUseCase,
    RedeemContractUseCase,
)
from infrastructure.client_repositories import ClientRepository
from infrastructure.pawnshop_repositories import (
    JsonCategoryRepository,
    JsonContractRepository,
    JsonPledgeRepository,
)
from presentation.controllers import (
    AddClientController,
    CategoryController,
    ClientModel,
    ContractController,
    EditClientController,
    MainController,
    PledgeController,
)
from presentation.http_handler import make_request_handler
from presentation.views import (
    CategoriesView,
    ContractsView,
    DetailView,
    EntityFormView,
    MainView,
    PledgesView,
)


# Собирает все слои приложения в одном месте (Composition Root)
def build_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    # Инфраструктура: хранилища (клиенты переключаются на YAML/PostgreSQL одной строкой)
    clients_repo = ClientRepository("clients.json")
    categories_repo = JsonCategoryRepository("categories.json")
    pledges_repo = JsonPledgeRepository("pledges.json")
    contracts_repo = JsonContractRepository("contracts.json")

    # Прикладной слой: сценарии использования (Use Cases)
    create_pledge_uc = CreatePledgeUseCase(categories_repo, pledges_repo)
    issue_contract_uc = IssueContractUseCase(clients_repo, pledges_repo, contracts_repo)
    redeem_contract_uc = RedeemContractUseCase(contracts_repo)
    mark_overdue_uc = MarkOverdueContractsUseCase(contracts_repo)
    delete_category_uc = DeleteCategoryUseCase(categories_repo, pledges_repo)
    delete_pledge_uc = DeletePledgeUseCase(pledges_repo, contracts_repo)
    delete_client_uc = DeleteClientUseCase(clients_repo, contracts_repo)

    # Представление: модель с Observer, экраны и контроллеры
    client_model = ClientModel(clients_repo)
    main_view = MainView()
    detail_view = DetailView()
    form_view = EntityFormView()

    main_controller = MainController(client_model, main_view, detail_view, delete_client_uc)
    add_client_controller = AddClientController(client_model, form_view)
    edit_client_controller = EditClientController(client_model, form_view)
    category_controller = CategoryController(
        categories_repo, delete_category_uc, CategoriesView(), form_view
    )
    pledge_controller = PledgeController(
        categories_repo,
        pledges_repo,
        contracts_repo,
        create_pledge_uc,
        delete_pledge_uc,
        PledgesView(),
        form_view,
    )
    contract_controller = ContractController(
        clients_repo,
        pledges_repo,
        contracts_repo,
        issue_contract_uc,
        redeem_contract_uc,
        mark_overdue_uc,
        ContractsView(),
        form_view,
    )

    handler_cls = make_request_handler(
        main_controller,
        add_client_controller,
        edit_client_controller,
        category_controller,
        pledge_controller,
        contract_controller,
    )
    return ThreadingHTTPServer((host, port), handler_cls)


if __name__ == "__main__":
    server = build_server()
    print("Сервер ломбарда запущен: http://127.0.0.1:8000 (Ctrl+C для остановки)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    finally:
        server.server_close()