import html
from urllib.parse import urlencode

from observer import Observer

# Общие пикми-розовые стили для всех страниц и форм
BASE_CSS = """
<style>
    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        background: linear-gradient(135deg, #ffe4ef 0%, #fff5f9 100%);
        color: #4a2536;
        margin: 0;
        padding: 36px 20px;
        min-height: 100vh;
        box-sizing: border-box;
    }
    .card {
        max-width: 1040px;
        margin: 0 auto;
        background: #ffffff;
        padding: 28px 30px;
        border-radius: 18px;
        border: 1px solid #fbcfe8;
        box-shadow: 0 10px 28px rgba(236, 72, 153, 0.14);
    }
    .card-sm { max-width: 560px; }
    .nav {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 22px;
        padding-bottom: 14px;
        border-bottom: 1px solid #fce7f3;
    }
    .nav a {
        padding: 8px 16px;
        border-radius: 10px;
        color: #9d174d;
        background: #fff1f7;
        font-weight: 500;
        text-decoration: none;
    }
    .nav a:hover { background: #fce7f3; text-decoration: none; }
    .nav a.active { background: #ec4899; color: #ffffff; }
    .header-row {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        margin-bottom: 14px;
    }
    .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    h1 { margin: 0; font-size: 24px; color: #9d174d; }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; margin-top: 12px; }
    th, td { text-align: left; padding: 11px 12px; border-bottom: 1px solid #fce7f3; font-size: 14px; }
    th { background: #fce7f3; color: #9d174d; font-weight: 600; white-space: nowrap; }
    th:first-child { border-top-left-radius: 10px; }
    th:last-child { border-top-right-radius: 10px; }
    tr:hover td { background: #fff1f7; }
    td.actions { white-space: nowrap; }
    .inline-form { display: inline-block; margin: 0 0 0 6px; }
    a { color: #db2777; text-decoration: none; font-weight: 500; }
    a:hover { color: #be185d; text-decoration: underline; }
    .sort-link { color: inherit; font-weight: 600; white-space: nowrap; }
    .sort-link:hover { color: #db2777; text-decoration: none; }
    .sort-active { color: #db2777; }
    .pagination { margin-top: 20px; display: flex; align-items: center; gap: 12px; color: #831843; }
    .btn {
        display: inline-block;
        padding: 8px 14px;
        background: #ec4899;
        color: #fff;
        border: none;
        border-radius: 10px;
        font-size: 14px;
        font-family: inherit;
        font-weight: 500;
        cursor: pointer;
        transition: background 0.15s ease;
    }
    .btn:hover { background: #db2777; text-decoration: none; }
    .btn-sm { padding: 6px 11px; font-size: 13px; }
    .btn-edit { background: #fbcfe8; color: #9d174d; }
    .btn-edit:hover { background: #f9a8d4; }
    .btn-soft { background: #fce7f3; color: #831843; }
    .btn-soft:hover { background: #fbcfe8; }
    .btn-red { background: #e11d48; }
    .btn-red:hover { background: #be123c; }
    .btn-submit { background: #db2777; }
    .btn-submit:hover { background: #be185d; }
    .badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
    }
    .badge-active { background: #fce7f3; color: #be185d; }
    .badge-redeemed { background: #dcfce7; color: #166534; }
    .badge-overdue { background: #ffe4e6; color: #be123c; }
    .badge-free { background: #f3e8ff; color: #7e22ce; }
    .info-list { list-style: none; padding: 0; margin: 15px 0 0; }
    .info-list li { padding: 10px 0; border-bottom: 1px solid #fce7f3; }
    .info-list b { display: inline-block; width: 150px; color: #9d174d; }
    .form-group { margin-bottom: 14px; }
    .form-group label { display: block; font-size: 14px; font-weight: 500; margin-bottom: 5px; color: #831843; }
    .form-group input, .form-group select, .form-group textarea {
        width: 100%;
        padding: 9px 12px;
        border: 1px solid #f9a8d4;
        border-radius: 10px;
        font-size: 14px;
        font-family: inherit;
        color: #4a2536;
        background: #ffffff;
        box-sizing: border-box;
    }
    .form-group textarea { min-height: 76px; resize: vertical; }
    .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
        outline: none;
        border-color: #ec4899;
        box-shadow: 0 0 0 3px rgba(236, 72, 153, 0.2);
    }
    .error-box {
        background: #ffe4e6;
        border: 1px solid #fda4af;
        color: #9f1239;
        padding: 12px 14px;
        border-radius: 10px;
        margin-bottom: 16px;
        font-size: 14px;
    }
    .notice-box {
        background: #fdf2f8;
        border: 1px solid #f9a8d4;
        color: #9d174d;
        padding: 12px 14px;
        border-radius: 10px;
        margin-bottom: 16px;
        font-size: 14px;
    }
    .empty { color: #9d174d; opacity: 0.75; padding: 18px 0; text-align: center; }
</style>
"""


# Экранирует текст перед вставкой в HTML (защита от XSS)
def _esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


# Формирует общую оболочку страницы с вкладками разделов
def _page_shell(title: str, active_tab: str, body_html: str) -> str:
    tabs = [
        ("clients", "/", "Клиенты"),
        ("categories", "/categories", "Категории"),
        ("pledges", "/pledges", "Залоги"),
        ("contracts", "/contracts", "Договоры"),
    ]
    nav_links = "".join(
        f'<a href="{href}" class="{"active" if key == active_tab else ""}">{label}</a>'
        for key, href, label in tabs
    )
    return (
        f"<!DOCTYPE html><html lang='ru'><head><meta charset='UTF-8'>"
        f"<title>{_esc(title)}</title>{BASE_CSS}</head><body>"
        f"<div class='card'><nav class='nav'>{nav_links}</nav>{body_html}</div>"
        f"</body></html>"
    )


# Формирует компактную оболочку для всплывающего окна формы
def _popup_shell(title: str, body_html: str) -> str:
    return (
        f"<!DOCTYPE html><html lang='ru'><head><meta charset='UTF-8'>"
        f"<title>{_esc(title)}</title>{BASE_CSS}</head><body>"
        f"<div class='card card-sm'>{body_html}</div>"
        f"</body></html>"
    )


# Возвращает HTML плашки ошибки или пустую строку
def _error_block(error: str | None) -> str:
    return f"<div class='error-box'>{_esc(error)}</div>" if error else ""


# Возвращает HTML информационного уведомления
def _notice_block(message: str | None) -> str:
    return f"<div class='notice-box'>{_esc(message)}</div>" if message else ""


# Скрипт открытия компактного дочернего окна
def _open_popup_js(url: str, win_name: str, width: int = 560, height: int = 680) -> str:
    return (
        f"window.open('{_esc(url)}','{_esc(win_name)}',"
        f"'width={width},height={height},scrollbars=yes'); return false;"
    )


# Представление главной таблицы клиентов (подписчик Observer)
class MainView(Observer):
    def __init__(self):
        self.html: str = ""

    def update(self, data: dict) -> None:
        if data.get("event") != "list_loaded":
            return
        items = data["items"]
        page = data["page"]
        total_pages = data["total_pages"]
        total_count = data["total_count"]
        sort_by = data["sort_by"]
        sort_dir = data["sort_dir"]
        error = data.get("error")

        # Генерирует заголовок столбца с переключением сортировки
        def sort_header(col: str, label: str) -> str:
            is_active = sort_by == col
            next_dir = "desc" if is_active and sort_dir == "asc" else "asc"
            arrow = (" ▲" if sort_dir == "asc" else " ▼") if is_active else ""
            qs = urlencode({"page": 1, "sort": col, "dir": next_dir})
            cls = "sort-link sort-active" if is_active else "sort-link"
            return f"<th><a class='{cls}' href='/?{qs}'>{label}{arrow}</a></th>"

        rows_html = ""
        for item in items:
            edit_js = _open_popup_js(f"/edit?id={item.client_id}", "editClient")
            rows_html += (
                f"<tr>"
                f"<td>{item.client_id}</td>"
                f"<td><a href='/client?id={item.client_id}' target='_blank'>{_esc(item.initials)}</a></td>"
                f"<td>{_esc(item.phone)}</td>"
                f"<td class='actions'>"
                f"<button class='btn btn-sm btn-edit' onclick=\"{edit_js}\">Редактировать</button>"
                f"<form class='inline-form' method='post' action='/delete' "
                f"onsubmit=\"return confirm('Удалить клиента №{item.client_id}?');\">"
                f"<input type='hidden' name='client_id' value='{item.client_id}'>"
                f"<input type='hidden' name='page' value='{page}'>"
                f"<input type='hidden' name='sort' value='{_esc(sort_by)}'>"
                f"<input type='hidden' name='dir' value='{_esc(sort_dir)}'>"
                f"<button type='submit' class='btn btn-sm btn-red'>Удалить</button>"
                f"</form></td></tr>"
            )

        if not rows_html:
            rows_html = "<tr><td colspan='4' class='empty'>Клиентов пока нет</td></tr>"

        prev_link = (
            f"<a class='btn btn-sm btn-soft' href='/?{urlencode({'page': page - 1, 'sort': sort_by, 'dir': sort_dir})}'>← Назад</a>"
            if page > 1
            else ""
        )
        next_link = (
            f"<a class='btn btn-sm btn-soft' href='/?{urlencode({'page': page + 1, 'sort': sort_by, 'dir': sort_dir})}'>Вперёд →</a>"
            if page < total_pages
            else ""
        )

        add_js = _open_popup_js("/add", "addClient")
        body = (
            f"<div class='header-row'>"
            f"<h1>Клиенты ломбарда ({total_count})</h1>"
            f"<button class='btn' onclick=\"{add_js}\">+ Добавить клиента</button>"
            f"</div>"
            f"{_error_block(error)}"
            f"<div class='table-wrap'><table><thead><tr>"
            f"{sort_header('client_id', 'ID')}"
            f"{sort_header('fio', 'ФИО')}"
            f"{sort_header('phone', 'Телефон')}"
            f"<th>Действия</th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table></div>"
            f"<div class='pagination'>{prev_link}"
            f"<span>Страница {page} из {total_pages}</span>{next_link}</div>"
        )
        self.html = _page_shell("Клиенты — Ломбард", "clients", body)


# Представление карточки клиента (подписчик Observer)
class DetailView(Observer):
    def __init__(self):
        self.html: str = ""

    def update(self, data: dict) -> None:
        if data.get("event") != "detail_loaded":
            return
        client = data.get("client")
        if client is None:
            body = (
                "<h1>Клиент не найден</h1>"
                "<p class='empty'>Запись с таким ID отсутствует.</p>"
                "<a class='btn btn-soft' href='/'>← К списку клиентов</a>"
            )
            self.html = _page_shell("Не найдено — Ломбард", "clients", body)
            return

        patronymic = client.patronymic or "—"
        email = client.email or "—"
        body = (
            f"<div class='header-row'>"
            f"<h1>{_esc(client.get_initials())}</h1>"
            f"<a class='btn btn-soft' href='/'>← К списку</a>"
            f"</div>"
            f"<ul class='info-list'>"
            f"<li><b>ID:</b> {client.client_id}</li>"
            f"<li><b>Фамилия:</b> {_esc(client.last_name)}</li>"
            f"<li><b>Имя:</b> {_esc(client.first_name)}</li>"
            f"<li><b>Отчество:</b> {_esc(patronymic)}</li>"
            f"<li><b>Паспорт:</b> {_esc(client.passport_series)} {_esc(client.passport_number)}</li>"
            f"<li><b>Телефон:</b> {_esc(client.phone)}</li>"
            f"<li><b>Email:</b> {_esc(email)}</li>"
            f"</ul>"
        )
        self.html = _page_shell(f"Клиент №{client.client_id}", "clients", body)


# Представление таблицы категорий залогового имущества
class CategoriesView:
    def render(self, categories: list, error: str | None = None) -> str:
        rows_html = ""
        for cat in categories:
            edit_js = _open_popup_js(f"/categories/edit?id={cat.category_id}", "editCategory", 520, 480)
            rows_html += (
                f"<tr>"
                f"<td>{cat.category_id}</td>"
                f"<td><b>{_esc(cat.name)}</b></td>"
                f"<td>{_esc(cat.description or '—')}</td>"
                f"<td class='actions'>"
                f"<button class='btn btn-sm btn-edit' onclick=\"{edit_js}\">Редактировать</button>"
                f"<form class='inline-form' method='post' action='/categories/delete' "
                f"onsubmit=\"return confirm('Удалить категорию №{cat.category_id}?');\">"
                f"<input type='hidden' name='category_id' value='{cat.category_id}'>"
                f"<button type='submit' class='btn btn-sm btn-red'>Удалить</button>"
                f"</form></td></tr>"
            )
        if not rows_html:
            rows_html = "<tr><td colspan='4' class='empty'>Категорий пока нет</td></tr>"

        add_js = _open_popup_js("/categories/add", "addCategory", 520, 480)
        body = (
            f"<div class='header-row'>"
            f"<h1>Категории имущества ({len(categories)})</h1>"
            f"<button class='btn' onclick=\"{add_js}\">+ Добавить категорию</button>"
            f"</div>"
            f"{_error_block(error)}"
            f"<div class='table-wrap'><table><thead><tr>"
            f"<th>ID</th><th>Название</th><th>Описание</th><th>Действия</th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table></div>"
        )
        return _page_shell("Категории — Ломбард", "categories", body)


# Представление таблицы предметов залога
class PledgesView:
    def render(self, rows: list[dict], error: str | None = None) -> str:
        rows_html = ""
        for row in rows:
            pledge = row["pledge"]
            contract_id = row["contract_id"]
            if contract_id:
                badge = f"<span class='badge badge-active'>Договор №{contract_id}</span>"
            else:
                badge = "<span class='badge badge-free'>Свободен</span>"
            edit_js = _open_popup_js(f"/pledges/edit?id={pledge.pledge_id}", "editPledge", 540, 560)
            rows_html += (
                f"<tr>"
                f"<td>{pledge.pledge_id}</td>"
                f"<td><b>{_esc(pledge.name)}</b></td>"
                f"<td>{_esc(row['category_name'])}</td>"
                f"<td>{_esc(pledge.estimated_value)} руб.</td>"
                f"<td>{_esc(pledge.condition_notes or '—')}</td>"
                f"<td>{badge}</td>"
                f"<td class='actions'>"
                f"<button class='btn btn-sm btn-edit' onclick=\"{edit_js}\">Редактировать</button>"
                f"<form class='inline-form' method='post' action='/pledges/delete' "
                f"onsubmit=\"return confirm('Удалить залог №{pledge.pledge_id}?');\">"
                f"<input type='hidden' name='pledge_id' value='{pledge.pledge_id}'>"
                f"<button type='submit' class='btn btn-sm btn-red'>Удалить</button>"
                f"</form></td></tr>"
            )
        if not rows_html:
            rows_html = "<tr><td colspan='7' class='empty'>Залогов пока нет</td></tr>"

        add_js = _open_popup_js("/pledges/add", "addPledge", 540, 560)
        body = (
            f"<div class='header-row'>"
            f"<h1>Предметы залога ({len(rows)})</h1>"
            f"<button class='btn' onclick=\"{add_js}\">+ Добавить залог</button>"
            f"</div>"
            f"{_error_block(error)}"
            f"<div class='table-wrap'><table><thead><tr>"
            f"<th>ID</th><th>Название</th><th>Категория</th><th>Оценка</th>"
            f"<th>Состояние</th><th>Статус</th><th>Действия</th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table></div>"
        )
        return _page_shell("Залоги — Ломбард", "pledges", body)


# Представление таблицы договоров займа
class ContractsView:
    _STATUS_LABELS = {
        "active": ("Активен", "badge-active"),
        "redeemed": ("Выкуплен", "badge-redeemed"),
        "overdue": ("Просрочен", "badge-overdue"),
    }

    def render(self, rows: list[dict], error: str | None = None, notice: str | None = None) -> str:
        rows_html = ""
        for row in rows:
            c = row["contract"]
            label, css_cls = self._STATUS_LABELS.get(c.status.value, (c.status.value, "badge-active"))
            redeem_btn = ""
            if c.status.value != "redeemed":
                redeem_btn = (
                    f"<form class='inline-form' method='post' action='/contracts/redeem' "
                    f"onsubmit=\"return confirm('Выкупить договор №{c.contract_id} ({row['debt']} руб.)?');\">"
                    f"<input type='hidden' name='contract_id' value='{c.contract_id}'>"
                    f"<button type='submit' class='btn btn-sm btn-submit'>Выкупить</button>"
                    f"</form>"
                )
            rows_html += (
                f"<tr>"
                f"<td>{c.contract_id}</td>"
                f"<td>{_esc(row['client_name'])}</td>"
                f"<td>{_esc(row['pledge_name'])}</td>"
                f"<td>{_esc(c.loan_amount)} руб.</td>"
                f"<td>{_esc(c.daily_rate)}%</td>"
                f"<td>{_esc(c.issue_date.isoformat())}</td>"
                f"<td>{_esc(c.due_date.isoformat())}</td>"
                f"<td>{_esc(row['debt'])} руб.</td>"
                f"<td><span class='badge {css_cls}'>{label}</span></td>"
                f"<td class='actions'>{redeem_btn}"
                f"<form class='inline-form' method='post' action='/contracts/delete' "
                f"onsubmit=\"return confirm('Удалить договор №{c.contract_id}?');\">"
                f"<input type='hidden' name='contract_id' value='{c.contract_id}'>"
                f"<button type='submit' class='btn btn-sm btn-red'>Удалить</button>"
                f"</form></td></tr>"
            )
        if not rows_html:
            rows_html = "<tr><td colspan='10' class='empty'>Договоров пока нет</td></tr>"

        add_js = _open_popup_js("/contracts/add", "addContract", 560, 640)
        body = (
            f"<div class='header-row'>"
            f"<h1>Договоры займа ({len(rows)})</h1>"
            f"<div class='toolbar'>"
            f"<form method='post' action='/contracts/mark-overdue'>"
            f"<button type='submit' class='btn btn-soft'>Проверить просрочку</button>"
            f"</form>"
            f"<button class='btn' onclick=\"{add_js}\">+ Оформить договор</button>"
            f"</div></div>"
            f"{_error_block(error)}{_notice_block(notice)}"
            f"<div class='table-wrap'><table><thead><tr>"
            f"<th>ID</th><th>Клиент</th><th>Залог</th><th>Займ</th><th>Ставка</th>"
            f"<th>Выдан</th><th>До</th><th>К выкупу</th><th>Статус</th><th>Действия</th>"
            f"</tr></thead><tbody>{rows_html}</tbody></table></div>"
        )
        return _page_shell("Договоры — Ломбард", "contracts", body)


# Единая переиспользуемая форма для всех сущностей (не Observer)
class EntityFormView:
    def render(
        self,
        title: str,
        action: str,
        submit_text: str,
        fields: list[dict],
        hidden: dict | None = None,
        error: str | None = None,
        can_submit: bool = True,
    ) -> str:
        hidden_html = "".join(
            f"<input type='hidden' name='{_esc(k)}' value='{_esc(v)}'>"
            for k, v in (hidden or {}).items()
        )
        fields_html = ""
        for field in fields:
            name = field["name"]
            label = field["label"]
            ftype = field.get("type", "text")
            value = field.get("value", "")
            required = " required" if field.get("required") else ""
            placeholder = f" placeholder='{_esc(field['placeholder'])}'" if field.get("placeholder") else ""

            if ftype == "textarea":
                control = f"<textarea name='{_esc(name)}'{placeholder}{required}>{_esc(value)}</textarea>"
            elif ftype == "select":
                opts = ""
                for opt_val, opt_label in field.get("options", []):
                    selected = " selected" if str(opt_val) == str(value) else ""
                    opts += f"<option value='{_esc(opt_val)}'{selected}>{_esc(opt_label)}</option>"
                control = f"<select name='{_esc(name)}'{required}>{opts}</select>"
            else:
                step = f" step='{_esc(field['step'])}'" if field.get("step") else ""
                control = (
                    f"<input type='{_esc(ftype)}' name='{_esc(name)}' "
                    f"value='{_esc(value)}'{step}{placeholder}{required}>"
                )
            fields_html += f"<div class='form-group'><label>{_esc(label)}</label>{control}</div>"

        submit_btn = (
            f"<button type='submit' class='btn btn-submit'>{_esc(submit_text)}</button>"
            if can_submit
            else ""
        )
        body = (
            f"<div class='header-row'><h1>{_esc(title)}</h1></div>"
            f"{_error_block(error)}"
            f"<form method='post' action='{_esc(action)}'>"
            f"{hidden_html}{fields_html}"
            f"<div class='toolbar'>{submit_btn}"
            f"<button type='button' class='btn btn-soft' onclick='window.close()'>Закрыть</button>"
            f"</div></form>"
        )
        return _popup_shell(title, body)

    # Перезагружает главное окно после сохранения и закрывает попап
    def render_success(self, message: str = "Сохранено") -> str:
        body = (
            f"<h1>{_esc(message)}</h1>"
            f"<p>Окно закроется автоматически...</p>"
            f"<a class='btn btn-soft' href='/' onclick='window.close(); return false;'>Закрыть</a>"
            f"<script>"
            f"if (window.opener && !window.opener.closed) {{ window.opener.location.reload(); }}"
            f"window.close();"
            f"</script>"
        )
        return _popup_shell(message, body)


# Страница ошибки 404 в общем стиле
def render_not_found(path: str) -> str:
    body = (
        f"<h1>404 — Страница не найдена</h1>"
        f"<p>Адрес <b>{_esc(path)}</b> не существует.</p>"
        f"<a class='btn btn-soft' href='/'>← На главную</a>"
    )
    return _page_shell("404 — Ломбард", "", body)