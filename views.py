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
    a { color: #2563eb; text-decoration: none; font-weight: 500; }
    a:hover { text-decoration: underline; }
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

    # Получаем данные от модели и перерисовываем таблицу
    def update(self, data: dict) -> None:
        if data.get("event") != "list_loaded":
            return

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
                f"</td>"
                f"</tr>"
            )

        page = data["page"]
        total_pages = data["total_pages"]
        nav = f"<span>Страница {page} из {total_pages}</span>"
        if page > 1:
            nav += f"<a class='btn' href='/?page={page - 1}'>← Назад</a>"
        if page < total_pages:
            nav += f"<a class='btn' href='/?page={page + 1}'>Вперёд →</a>"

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
                    <tr><th>ID</th><th>ФИО</th><th>Телефон</th><th>Действия</th></tr>
                    {rows}
                </table>
                <div class="pagination">{nav}</div>
            </div>
        </body></html>"""


class DetailView(Observer):
    def __init__(self):
        self.html = ""

    # Получаем полную инфу о клиенте и рисуем карточку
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


class AddClientView:
    # Рисуем форму добавления нового клиента
    def render(self, error: str | None = None, values: dict | None = None) -> str:
        v = values or {}
        error_html = f"<div class='error-box'>{error}</div>" if error else ""

        return f"""<!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>Добавить клиента</title>{BASE_CSS}</head>
        <body>
            <div class="card">
                <h1 style="margin-bottom: 18px;">Новый клиент</h1>
                {error_html}
                <form method="POST" action="/add">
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
                    <button type="submit" class="btn btn-green">Сохранить</button>
                </form>
            </div>
        </body></html>"""

    # После успеха обновляем главное окно и закрываем текущее
    def render_success(self) -> str:
        return """<!DOCTYPE html>
        <html lang="ru"><head><meta charset="UTF-8"></head>
        <body>
            <script>
                if (window.opener) { window.opener.location.reload(); }
                window.close();
            </script>
        </body></html>"""


class EditClientView:
    # Рисуем форму редактирования с подставленными данными клиента
    def render(self, client_id: int, values: dict | None = None, error: str | None = None) -> str:
        v = values or {}
        error_html = f"<div class='error-box'>{error}</div>" if error else ""

        return f"""<!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>Редактировать клиента #{client_id}</title>{BASE_CSS}</head>
        <body>
            <div class="card">
                <h1 style="margin-bottom: 18px;">Редактирование клиента #{client_id}</h1>
                {error_html}
                <form method="POST" action="/edit">
                    <input type="hidden" name="client_id" value="{client_id}">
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
                    <button type="submit" class="btn btn-edit">Сохранить изменения</button>
                </form>
            </div>
        </body></html>"""

    # Показываем сообщение, если клиент не найден
    def render_not_found(self) -> str:
        return f"""<!DOCTYPE html>
        <html lang="ru"><head><meta charset="UTF-8"><title>Клиент не найден</title>{BASE_CSS}</head>
        <body><div class="card"><h1>Клиент не найден</h1></div></body></html>"""

    # После сохранения обновляем главное окно и закрываем форму
    def render_success(self) -> str:
        return """<!DOCTYPE html>
        <html lang="ru"><head><meta charset="UTF-8"></head>
        <body>
            <script>
                if (window.opener) { window.opener.location.reload(); }
                window.close();
            </script>
        </body></html>"""