from observer import Observer

# Общие стили для всех страниц
BASE_CSS = """
<style>
    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        background: #f4f6f9;
        color: #222;
        margin: 0;
        padding: 40px 20px;
    }
    .card {
        max-width: 820px;
        margin: 0 auto;
        background: #fff;
        padding: 30px;
        border-radius: 12px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
    }
    .header-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
    h1 { margin: 0; font-size: 24px; color: #111; }
    table { width: 100%; border-collapse: collapse; margin-top: 15px; }
    th, td { text-align: left; padding: 12px 14px; border-bottom: 1px solid #eee; }
    th { background: #f9fafb; color: #555; font-weight: 600; }
    tr:hover td { background: #f8faff; }
    td.actions { white-space: nowrap; }
    .inline-form { display: inline-block; margin: 0 0 0 6px; }
    a { color: #2563eb; text-decoration: none; font-weight: 500; }
    a:hover { text-decoration: underline; }
    .sort-link { color: inherit; font-weight: 600; white-space: nowrap; }
    .sort-link:hover { color: #2563eb; text-decoration: none; }
    .sort-active { color: #2563eb; }
    .pagination { margin-top: 20px; display: flex; align-items: center; gap: 12px; }
    .btn {
        display: inline-block;
        padding: 8px 14px;
        background: #2563eb;
        color: #fff;
        border: none;
        border-radius: 6px;
        font-size: 14px;
        cursor: pointer;
    }
    .btn:hover { background: #1d4ed8; text-decoration: none; }
    .btn-sm { padding: 6px 12px; font-size: 13px; }
    .btn-green { background: #16a34a; }
    .btn-green:hover { background: #15803d; }
    .btn-edit { background: #d97706; }
    .btn-edit:hover { background: #b45309; }
    .btn-red { background: #dc2626; }
    .btn-red:hover { background: #b91c1c; }
    .info-list { list-style: none; padding: 0; margin: 15px 0 0; }
    .info-list li { padding: 10px 0; border-bottom: 1px solid #eee; }
    .info-list b { display: inline-block; width: 130px; color: #555; }
    .form-group { margin-bottom: 14px; }
    .form-group label { display: block; font-size: 14px; font-weight: 500; margin-bottom: 5px; color: #444; }
    .form-group input {
        width: 100%;
        padding: 9px 12px;
        border: 1px solid #d1d5db;
        border-radius: 6px;
        font-size: 14px;
        box-sizing: border-box;
    }
    .error-box {
        background: #fee2e2;
        color: #b91c1c;
        padding: 12px;
        border-radius: 6px;
        margin-bottom: 16px;
        font-size: 14px;
    }
</style>
"""


class MainView(Observer):
    def __init__(self):
        self.html = ""

    # Формирует заголовок столбца со ссылкой и стрелкой сортировки
    def _sort_header(self, label: str, field: str, current_sort: str, current_dir: str) -> str:
        if current_sort == field:
            next_dir = "desc" if current_dir == "asc" else "asc"
            arrow = "↑" if current_dir == "asc" else "↓"
            css_class = "sort-link sort-active"
        else:
            next_dir = "asc"
            arrow = "↕"
            css_class = "sort-link"
        return (
            f"<th><a class='{css_class}' href='/?page=1&sort={field}&dir={next_dir}'>"
            f"{label} {arrow}</a></th>"
        )

    # Получает данные от модели и перерисовывает таблицу
    def update(self, data: dict) -> None:
        if data.get("event") != "list_loaded":
            return

        page = data["page"]
        total_pages = data["total_pages"]
        sort_by = data["sort_by"]
        sort_dir = data["sort_dir"]

        headers = (
            self._sort_header("ID", "client_id", sort_by, sort_dir)
            + self._sort_header("ФИО", "fio", sort_by, sort_dir)
            + self._sort_header("Телефон", "phone", sort_by, sort_dir)
            + "<th>Действия</th>"
        )

        rows = ""
        for c in data["clients"]:
            rows += (
                f"<tr>"
                f"<td>{c.client_id}</td>"
                f"<td><a href='/client?id={c.client_id}' target='_blank'>{c.initials}</a></td>"
                f"<td>{c.phone}</td>"
                f"<td class='actions'>"
                f"<button class='btn btn-sm btn-edit' "
                f"onclick=\"window.open('/edit?id={c.client_id}', '_blank', 'width=520,height=680')\">"
                f"Редактировать</button>"
                f"<form method='POST' action='/delete' class='inline-form' "
                f"onsubmit=\"return confirm('Удалить клиента {c.initials}?');\">"
                f"<input type='hidden' name='client_id' value='{c.client_id}'>"
                f"<input type='hidden' name='page' value='{page}'>"
                f"<input type='hidden' name='sort' value='{sort_by}'>"
                f"<input type='hidden' name='dir' value='{sort_dir}'>"
                f"<button type='submit' class='btn btn-sm btn-red'>Удалить</button>"
                f"</form>"
                f"</td>"
                f"</tr>"
            )

        if not rows:
            rows = (
                "<tr><td colspan='4' style='text-align:center;color:#777;'>"
                "Список клиентов пуст</td></tr>"
            )

        nav = f"<span>Страница {page} из {total_pages}</span>"
        if page > 1:
            nav += f"<a class='btn' href='/?page={page - 1}&sort={sort_by}&dir={sort_dir}'>← Назад</a>"
        if page < total_pages:
            nav += f"<a class='btn' href='/?page={page + 1}&sort={sort_by}&dir={sort_dir}'>Вперёд →</a>"

        self.html = f"""<!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>Клиенты</title>{BASE_CSS}</head>
        <body>
            <div class="card">
                <div class="header-row">
                    <h1>Список клиентов</h1>
                    <button class="btn btn-green" onclick="window.open('/add', '_blank', 'width=520,height=680')">
                        + Добавить клиента
                    </button>
                </div>
                <table>
                    <tr>{headers}</tr>
                    {rows}
                </table>
                <div class="pagination">{nav}</div>
            </div>
        </body></html>"""


class DetailView(Observer):
    def __init__(self):
        self.html = ""

    # Получает полную информацию о клиенте и рисует карточку
    def update(self, data: dict) -> None:
        if data.get("event") != "detail_loaded":
            return

        c = data["client"]
        if c is None:
            self.html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="UTF-8">{BASE_CSS}</head>
            <body><div class="card"><h1>Клиент не найден</h1></div></body></html>"""
            return

        self.html = f"""<!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>Клиент #{c.client_id}</title>{BASE_CSS}</head>
        <body>
            <div class="card">
                <h1>Карточка клиента #{c.client_id}</h1>
                <ul class="info-list">
                    <li><b>Фамилия:</b> {c.last_name}</li>
                    <li><b>Имя:</b> {c.first_name}</li>
                    <li><b>Отчество:</b> {c.patronymic or '—'}</li>
                    <li><b>Паспорт:</b> {c.passport_series} {c.passport_number}</li>
                    <li><b>Телефон:</b> {c.phone}</li>
                    <li><b>Email:</b> {c.email or '—'}</li>
                </ul>
            </div>
        </body></html>"""


class ClientFormView:
    # Единая форма для добавления и редактирования клиента
    def render(
        self,
        title: str,
        action: str,
        button_text: str,
        button_class: str = "btn-green",
        values: dict | None = None,
        client_id: int | None = None,
        error: str | None = None,
    ) -> str:
        v = values or {}
        error_html = f"<div class='error-box'>{error}</div>" if error else ""
        hidden_id = (
            f"<input type='hidden' name='client_id' value='{client_id}'>"
            if client_id is not None
            else ""
        )

        return f"""<!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>{title}</title>{BASE_CSS}</head>
        <body>
            <div class="card">
                <h1 style="margin-bottom: 18px;">{title}</h1>
                {error_html}
                <form method="POST" action="{action}">
                    {hidden_id}
                    <div class="form-group">
                        <label>Фамилия *</label>
                        <input name="last_name" value="{v.get('last_name', '')}" required>
                    </div>
                    <div class="form-group">
                        <label>Имя *</label>
                        <input name="first_name" value="{v.get('first_name', '')}" required>
                    </div>
                    <div class="form-group">
                        <label>Отчество</label>
                        <input name="patronymic" value="{v.get('patronymic', '')}">
                    </div>
                    <div class="form-group">
                        <label>Серия паспорта (4 цифры) *</label>
                        <input name="passport_series" value="{v.get('passport_series', '')}" required>
                    </div>
                    <div class="form-group">
                        <label>Номер паспорта (6 цифр) *</label>
                        <input name="passport_number" value="{v.get('passport_number', '')}" required>
                    </div>
                    <div class="form-group">
                        <label>Телефон (+7... или 8...) *</label>
                        <input name="phone" value="{v.get('phone', '')}" required>
                    </div>
                    <div class="form-group">
                        <label>Email</label>
                        <input name="email" value="{v.get('email', '')}">
                    </div>
                    <button type="submit" class="btn {button_class}">{button_text}</button>
                </form>
            </div>
        </body></html>"""

    # Сообщение, если клиент не найден
    def render_not_found(self) -> str:
        return f"""<!DOCTYPE html>
        <html lang="ru"><head><meta charset="UTF-8"><title>Клиент не найден</title>{BASE_CSS}</head>
        <body><div class="card"><h1>Клиент не найден</h1></div></body></html>"""

    # Обновляет главное окно и закрывает форму после успешного сохранения
    def render_success(self) -> str:
        return """<!DOCTYPE html>
        <html lang="ru"><head><meta charset="UTF-8"></head>
        <body>
            <script>
                if (window.opener) { window.opener.location.reload(); }
                window.close();
            </script>
        </body></html>"""