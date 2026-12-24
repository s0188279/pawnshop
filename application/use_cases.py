from datetime import date

from application.dto import (
    ContractResult,
    CreatePledgeRequest,
    IssueContractRequest,
    RedeemResult,
)
from application.ports import (
    CategoryRepository,
    Client_rep_base,
    ContractRepository,
    PledgeRepository,
)
from domain.entities import Contract, LoanPolicy, Pledge


# Добавляет залог только в существующую категорию
class CreatePledgeUseCase:
    def __init__(self, categories: CategoryRepository, pledges: PledgeRepository):
        self._categories = categories
        self._pledges = pledges

    def execute(self, request: CreatePledgeRequest) -> Pledge:
        if self._categories.get_by_id(request.category_id) is None:
            raise ValueError("Выбранная категория не найдена")
        pledge = Pledge(
            pledge_id=1,
            category_id=request.category_id,
            name=request.name,
            estimated_value=request.estimated_value,
            condition_notes=request.condition_notes or None,
        )
        return self._pledges.add(pledge)


# Оформляет договор займа со всеми проверками предметной области
class IssueContractUseCase:
    def __init__(
        self,
        clients: Client_rep_base,
        pledges: PledgeRepository,
        contracts: ContractRepository,
    ):
        self._clients = clients
        self._pledges = pledges
        self._contracts = contracts

    def execute(self, request: IssueContractRequest) -> ContractResult:
        if self._clients.get_by_id(request.client_id) is None:
            raise ValueError("Выбранный клиент не найден")
        pledge = self._pledges.get_by_id(request.pledge_id)
        if pledge is None:
            raise ValueError("Выбранный залог не найден")
        if self._contracts.find_by_pledge_id(request.pledge_id) is not None:
            raise ValueError("Для этого залога уже оформлен договор")

        # Временный ID=1 нужен для валидации, настоящий выдаст репозиторий
        contract = Contract(
            contract_id=1,
            client_id=request.client_id,
            pledge_id=request.pledge_id,
            loan_amount=request.loan_amount,
            daily_rate=request.daily_rate,
            issue_date=request.issue_date,
            due_date=request.due_date,
        )
        LoanPolicy.validate_loan(pledge, contract.loan_amount)
        saved = self._contracts.add(contract)
        return ContractResult.from_domain(saved)


# Выкупает залог с начислением процентов за прошедшие дни
class RedeemContractUseCase:
    def __init__(self, contracts: ContractRepository):
        self._contracts = contracts

    def execute(self, contract_id: int, on_date: date | str | None = None) -> RedeemResult:
        contract = self._contracts.get_by_id(contract_id)
        if contract is None:
            raise ValueError("Договор не найден")
        total = contract.redeem(on_date or date.today())
        self._contracts.replace_by_id(contract_id, contract)
        return RedeemResult(
            contract_id=contract.contract_id,
            total_paid=str(total),
            status=contract.status.value,
        )


# Помечает просроченными все активные договоры, у которых прошёл срок
class MarkOverdueContractsUseCase:
    def __init__(self, contracts: ContractRepository):
        self._contracts = contracts

    def execute(self, today: date | str | None = None) -> int:
        target_date = today or date.today()
        updated_count = 0
        for contract in self._contracts.get_all():
            if contract.mark_overdue(target_date):
                self._contracts.replace_by_id(contract.contract_id, contract)
                updated_count += 1
        return updated_count


# Удаляет категорию, если в ней нет залогов
class DeleteCategoryUseCase:
    def __init__(self, categories: CategoryRepository, pledges: PledgeRepository):
        self._categories = categories
        self._pledges = pledges

    def execute(self, category_id: int) -> bool:
        if self._pledges.exists_by_category(category_id):
            raise ValueError("Нельзя удалить категорию: к ней привязаны залоги")
        return self._categories.delete_by_id(category_id)


# Удаляет залог, если по нему ещё нет договора
class DeletePledgeUseCase:
    def __init__(self, pledges: PledgeRepository, contracts: ContractRepository):
        self._pledges = pledges
        self._contracts = contracts

    def execute(self, pledge_id: int) -> bool:
        if self._contracts.find_by_pledge_id(pledge_id) is not None:
            raise ValueError("Нельзя удалить залог: по нему уже оформлен договор")
        return self._pledges.delete_by_id(pledge_id)


# Удаляет клиента, если на него не оформлены договоры
class DeleteClientUseCase:
    def __init__(self, clients: Client_rep_base, contracts: ContractRepository):
        self._clients = clients
        self._contracts = contracts

    def execute(self, client_id: int) -> bool:
        if self._contracts.exists_by_client(client_id):
            raise ValueError("Нельзя удалить клиента: на него оформлены договоры")
        return self._clients.delete_by_id(client_id)