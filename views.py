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
        max-width: 800px;
        margin: 0 auto;
        background: #fff;
        padding: 30px;
        border-radius: 12px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
    }
    h1 { margin-top: 0; font-size: 24px; color: #111; }
    table { width: 100%; border-collapse: collapse; margin-top: 15px; }
    th, td { text-align: left; padding: 12px 14px; border-bottom: 1px solid #eee; }
    th { background: #f9fafb; color: #555; font-weight: 600; }
    tr:hover td { background: #f8faff; }
    a { color: #2563eb; text-decoration: none; font-weight: 500; }
    a:hover { text-decoration: underline; }
    .pagination { margin-top: 20px; display: flex; align-items: center; gap: 12px; }
    .btn {
        display: inline-block;
        padding: 8px 14px;
        background: #2563eb;
        color: #fff;
        border-radius: 6px;
        font-size: 14px;
    }
    .btn:hover { background: #1d4ed8; text-decoration: none; }
    .info-list { list-style: none; padding: 0; margin: 15px 0 0; }
    .info-list li { padding: 10px 0; border-bottom: 1px solid #eee; }
    .info-list b { display: inline-block; width: 130px; color: #555; }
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
                <h1>Список клиентов</h1>
                <table>
                    <tr><th>ID</th><th>ФИО (клик для деталей)</th><th>Телефон</th></tr>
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