from dataclasses import dataclass

from domain.entities import Contract


# Входные данные для добавления предмета залога
@dataclass(frozen=True)
class CreatePledgeRequest:
    category_id: int
    name: str
    estimated_value: str
    condition_notes: str = ""


# Входные данные для оформления договора займа
@dataclass(frozen=True)
class IssueContractRequest:
    client_id: int
    pledge_id: int
    loan_amount: str
    daily_rate: str
    issue_date: str
    due_date: str


# Ответ со сведениями о созданном договоре
@dataclass(frozen=True)
class ContractResult:
    contract_id: int
    client_id: int
    pledge_id: int
    loan_amount: str
    daily_rate: str
    issue_date: str
    due_date: str
    status: str

    # Переводит доменный договор в выходной DTO
    @classmethod
    def from_domain(cls, contract: Contract) -> "ContractResult":
        return cls(
            contract_id=contract.contract_id,
            client_id=contract.client_id,
            pledge_id=contract.pledge_id,
            loan_amount=str(contract.loan_amount),
            daily_rate=str(contract.daily_rate),
            issue_date=contract.issue_date.isoformat(),
            due_date=contract.due_date.isoformat(),
            status=contract.status.value,
        )


# Ответ с итогом выкупа залога
@dataclass(frozen=True)
class RedeemResult:
    contract_id: int
    total_paid: str
    status: str