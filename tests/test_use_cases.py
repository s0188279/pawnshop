import os
import tempfile
import unittest
from decimal import Decimal

from application.dto import CreatePledgeRequest, IssueContractRequest
from application.use_cases import (
    CreatePledgeUseCase,
    DeleteCategoryUseCase,
    DeleteClientUseCase,
    DeletePledgeUseCase,
    IssueContractUseCase,
    MarkOverdueContractsUseCase,
    RedeemContractUseCase,
)
from domain.client import Client
from domain.entities import Category
from infrastructure.client_repositories import Client_rep_json
from infrastructure.pawnshop_repositories import (
    InMemoryCategoryRepository,
    InMemoryClientRepository,
    InMemoryContractRepository,
    InMemoryPledgeRepository,
)


# Собирает валидного тестового клиента
def _make_client(passport_number: str = "123456") -> Client:
    return Client(
        client_id=1,
        last_name="Иванов",
        first_name="Иван",
        patronymic="Иванович",
        passport_series="1234",
        passport_number=passport_number,
        phone="+79991112233",
        email="ivanov@example.com",
    )


class TestPawnshopUseCases(unittest.TestCase):
    # Перед каждым тестом создаёт свежие пустые InMemory-репозитории
    def setUp(self):
        self.clients = InMemoryClientRepository()
        self.categories = InMemoryCategoryRepository()
        self.pledges = InMemoryPledgeRepository()
        self.contracts = InMemoryContractRepository()

        self.client = self.clients.add(_make_client())
        self.category = self.categories.add(Category(1, "Золото"))
        self.pledge = CreatePledgeUseCase(self.categories, self.pledges).execute(
            CreatePledgeRequest(
                category_id=self.category.category_id,
                name="Кольцо 585",
                estimated_value="10000",
            )
        )

    def test_issue_contract_success(self):
        uc = IssueContractUseCase(self.clients, self.pledges, self.contracts)
        result = uc.execute(
            IssueContractRequest(
                client_id=self.client.client_id,
                pledge_id=self.pledge.pledge_id,
                loan_amount="6000",
                daily_rate="1.0",
                issue_date="2026-12-01",
                due_date="2026-12-10",
            )
        )
        self.assertEqual(result.status, "active")
        self.assertEqual(result.loan_amount, "6000.00")
        self.assertIsNotNone(self.contracts.get_by_id(result.contract_id))

    def test_issue_contract_rejects_excess_loan(self):
        uc = IssueContractUseCase(self.clients, self.pledges, self.contracts)
        with self.assertRaises(ValueError):
            uc.execute(
                IssueContractRequest(
                    client_id=self.client.client_id,
                    pledge_id=self.pledge.pledge_id,
                    loan_amount="15000",
                    daily_rate="1.0",
                    issue_date="2026-12-01",
                    due_date="2026-12-10",
                )
            )

    def test_issue_contract_enforces_one_to_one_pledge(self):
        uc = IssueContractUseCase(self.clients, self.pledges, self.contracts)
        req = IssueContractRequest(
            client_id=self.client.client_id,
            pledge_id=self.pledge.pledge_id,
            loan_amount="5000",
            daily_rate="1.0",
            issue_date="2026-12-01",
            due_date="2026-12-10",
        )
        uc.execute(req)
        with self.assertRaises(ValueError):
            uc.execute(req)

    def test_redeem_contract_and_double_redeem_block(self):
        issue = IssueContractUseCase(self.clients, self.pledges, self.contracts)
        created = issue.execute(
            IssueContractRequest(
                client_id=self.client.client_id,
                pledge_id=self.pledge.pledge_id,
                loan_amount="5000",
                daily_rate="1.0",
                issue_date="2026-12-01",
                due_date="2026-12-10",
            )
        )
        redeem = RedeemContractUseCase(self.contracts)
        res = redeem.execute(created.contract_id, on_date="2026-12-11")
        self.assertEqual(res.status, "redeemed")
        self.assertEqual(Decimal(res.total_paid), Decimal("5500.00"))
        with self.assertRaises(ValueError):
            redeem.execute(created.contract_id, on_date="2026-12-12")

    def test_mark_overdue_contracts(self):
        issue = IssueContractUseCase(self.clients, self.pledges, self.contracts)
        created = issue.execute(
            IssueContractRequest(
                client_id=self.client.client_id,
                pledge_id=self.pledge.pledge_id,
                loan_amount="4000",
                daily_rate="0.5",
                issue_date="2026-12-01",
                due_date="2026-12-10",
            )
        )
        count = MarkOverdueContractsUseCase(self.contracts).execute(today="2026-12-15")
        self.assertEqual(count, 1)
        self.assertEqual(self.contracts.get_by_id(created.contract_id).status.value, "overdue")

    def test_delete_guards(self):
        IssueContractUseCase(self.clients, self.pledges, self.contracts).execute(
            IssueContractRequest(
                client_id=self.client.client_id,
                pledge_id=self.pledge.pledge_id,
                loan_amount="3000",
                daily_rate="0.5",
                issue_date="2026-12-01",
                due_date="2026-12-10",
            )
        )
        with self.assertRaises(ValueError):
            DeleteCategoryUseCase(self.categories, self.pledges).execute(self.category.category_id)
        with self.assertRaises(ValueError):
            DeletePledgeUseCase(self.pledges, self.contracts).execute(self.pledge.pledge_id)
        with self.assertRaises(ValueError):
            DeleteClientUseCase(self.clients, self.contracts).execute(self.client.client_id)

    # Проверяет, что InMemory и JSON-репозиторий клиентов ведут себя одинаково
    def test_client_repository_contract(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "clients.json")
            for repo in (InMemoryClientRepository(), Client_rep_json(json_path)):
                c1 = repo.add(_make_client("111111"))
                c2 = repo.add(_make_client("222222"))
                self.assertEqual(repo.get_count(), 2)
                self.assertEqual(repo.get_by_id(c1.client_id).passport_number, "111111")
                page = repo.get_k_n_short_list(1, 1, sort_by="client_id", sort_dir="desc")
                self.assertEqual(page[0].client_id, c2.client_id)
                self.assertTrue(repo.delete_by_id(c1.client_id))
                self.assertEqual(repo.get_count(), 1)


if __name__ == "__main__":
    unittest.main()