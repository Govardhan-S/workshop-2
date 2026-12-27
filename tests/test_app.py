import os
import sqlite3
import tempfile
import unittest
from datetime import date

from app import create_app


class ExpenseTrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = os.path.join(self.temp_dir.name, "expenses.db")
        self.app = create_app({"TESTING": True, "DATABASE": database})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_expense(self, amount="450.00"):
        return self.client.post(
            "/expenses",
            data={
                "description": "Lunch",
                "amount": amount,
                "category": "Food",
                "expense_date": date.today().isoformat(),
            },
        )

    def test_add_expense_updates_history_and_totals(self):
        response = self.add_expense()

        self.assertEqual(response.status_code, 302)
        page = self.client.get("/")
        self.assertIn(b"Lunch", page.data)
        self.assertIn("₹450.00".encode(), page.data)
        self.assertIn(b"1 total", page.data)

    def test_invalid_amount_is_rejected(self):
        response = self.add_expense("0")

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Enter an amount greater than zero", response.data)
        self.assertIn(b"0", response.data)

    def test_expense_can_be_deleted(self):
        self.add_expense()
        with self.app.app_context():
            database = self.app.config["DATABASE"]
            with sqlite3.connect(database) as db:
                row = db.execute("SELECT id FROM expenses").fetchone()

        response = self.client.post(f"/expenses/{row[0]}/delete")

        self.assertEqual(response.status_code, 302)
        page = self.client.get("/")
        self.assertIn(b"Your ledger starts here", page.data)


if __name__ == "__main__":
    unittest.main()
