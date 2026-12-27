import os
import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, abort, current_app, g, redirect, render_template, request, url_for


CATEGORIES = (
    "Food",
    "Transport",
    "Housing",
    "Utilities",
    "Health",
    "Shopping",
    "Other",
)
MAX_AMOUNT = Decimal("999999999.99")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    database_path = Path(current_app.config["DATABASE"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                amount_cents INTEGER NOT NULL,
                category TEXT NOT NULL,
                expense_date TEXT NOT NULL
            )
            """
        )


def format_inr(amount_cents):
    return f"₹{Decimal(amount_cents) / 100:,.2f}"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", "expenses.db"),
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    app.jinja_env.filters["inr"] = format_inr
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    def render_dashboard(error=None, form_data=None):
        db = get_db()
        today = date.today()
        expenses = db.execute(
            """
            SELECT id, description, amount_cents, category, expense_date
            FROM expenses
            ORDER BY expense_date DESC, id DESC
            """
        ).fetchall()
        month_total = db.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM expenses
            WHERE substr(expense_date, 1, 7) = ?
            """,
            (today.strftime("%Y-%m"),),
        ).fetchone()[0]
        all_time_total = db.execute(
            "SELECT COALESCE(SUM(amount_cents), 0) FROM expenses"
        ).fetchone()[0]
        return render_template(
            "index.html",
            categories=CATEGORIES,
            expenses=expenses,
            month_total=month_total,
            all_time_total=all_time_total,
            expense_count=len(expenses),
            today=today.isoformat(),
            error=error,
            form_data=form_data or {},
        )

    @app.get("/")
    def home():
        return render_dashboard()

    @app.post("/expenses")
    def add_expense():
        description = request.form.get("description", "").strip()
        amount_text = request.form.get("amount", "").strip()
        category = request.form.get("category", "")
        expense_date = request.form.get("expense_date", "")

        if not description or len(description) > 80:
            error = "Enter a description of 1 to 80 characters."
        elif category not in CATEGORIES:
            error = "Choose a category from the list."
        else:
            try:
                amount = Decimal(amount_text)
                if (
                    not amount.is_finite()
                    or amount <= 0
                    or amount > MAX_AMOUNT
                    or amount.as_tuple().exponent < -2
                ):
                    raise InvalidOperation
            except InvalidOperation:
                error = "Enter an amount greater than zero with up to two decimal places."
            else:
                try:
                    parsed_date = date.fromisoformat(expense_date)
                except ValueError:
                    error = "Choose a valid date."
                else:
                    db = get_db()
                    db.execute(
                        """
                        INSERT INTO expenses
                            (description, amount_cents, category, expense_date)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            description,
                            int(amount * 100),
                            category,
                            parsed_date.isoformat(),
                        ),
                    )
                    db.commit()
                    return redirect(url_for("home"))

        return render_dashboard(error=error, form_data=request.form), 400

    @app.post("/expenses/<int:expense_id>/delete")
    def delete_expense(expense_id):
        db = get_db()
        cursor = db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        if cursor.rowcount == 0:
            abort(404)
        db.commit()
        return redirect(url_for("home"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
