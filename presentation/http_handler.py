from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from presentation.controllers import (
    AddClientController,
    CategoryController,
    ContractController,
    EditClientController,
    MainController,
    PledgeController,
)
from presentation.views import render_not_found


# Достаёт первое значение параметра из словаря parse_qs
def _first(params: dict, key: str, default: str = "") -> str:
    values = params.get(key)
    return values[0] if values else default


# Безопасно парсит целое число из строки запроса или формы
def _as_int(params: dict, key: str, default: int = 0) -> int:
    try:
        return int(_first(params, key, str(default)))
    except ValueError:
        return default


# Собирает класс RequestHandler с переданными контроллерами (без глобальных переменных)
def make_request_handler(
    main_controller: MainController,
    add_client_controller: AddClientController,
    edit_client_controller: EditClientController,
    category_controller: CategoryController,
    pledge_controller: PledgeController,
    contract_controller: ContractController,
) -> type[BaseHTTPRequestHandler]:
    class RequestHandler(BaseHTTPRequestHandler):
        # Отправляет HTML-ответ в UTF-8 и игнорирует обрывы сокета
        def _send_html(self, content: str, status: int = 200) -> None:
            encoded = content.encode("utf-8")
            try:
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        # Выполняет PRG-редирект 303 See Other
        def _redirect(self, location: str) -> None:
            try:
                self.send_response(303)
                self.send_header("Location", location)
                self.send_header("Content-Length", "0")
                self.end_headers()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        # Читает тело POST-формы в плоский словарь строк
        def _read_form(self) -> dict[str, str]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length).decode("utf-8")
            parsed = parse_qs(raw, keep_blank_values=True)
            return {key: vals[0] if vals else "" for key, vals in parsed.items()}

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            if path == "/":
                html = main_controller.show_main_page(
                    page=_as_int(query, "page", 1),
                    sort_by=_first(query, "sort", "client_id"),
                    sort_dir=_first(query, "dir", "asc"),
                    error=_first(query, "error") or None,
                )
                self._send_html(html)
            elif path == "/client":
                self._send_html(main_controller.show_client_detail(_as_int(query, "id")))
            elif path == "/add":
                self._send_html(add_client_controller.show_form())
            elif path == "/edit":
                self._send_html(edit_client_controller.show_form(_as_int(query, "id")))
            elif path == "/categories":
                self._send_html(category_controller.show_list(error=_first(query, "error") or None))
            elif path == "/categories/add":
                self._send_html(category_controller.show_add_form())
            elif path == "/categories/edit":
                self._send_html(category_controller.show_edit_form(_as_int(query, "id")))
            elif path == "/pledges":
                self._send_html(pledge_controller.show_list(error=_first(query, "error") or None))
            elif path == "/pledges/add":
                self._send_html(pledge_controller.show_add_form())
            elif path == "/pledges/edit":
                self._send_html(pledge_controller.show_edit_form(_as_int(query, "id")))
            elif path == "/contracts":
                self._send_html(
                    contract_controller.show_list(
                        error=_first(query, "error") or None,
                        notice=_first(query, "notice") or None,
                    )
                )
            elif path == "/contracts/add":
                self._send_html(contract_controller.show_add_form())
            else:
                self._send_html(render_not_found(path), status=404)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            form = self._read_form()

            if path == "/add":
                self._send_html(add_client_controller.submit_form(form))
            elif path == "/edit":
                client_id = int(form.get("client_id") or 0)
                self._send_html(edit_client_controller.submit_form(client_id, form))
            elif path == "/delete":
                target = main_controller.delete_client(
                    client_id=int(form.get("client_id") or 0),
                    page=int(form.get("page") or 1),
                    sort_by=form.get("sort", "client_id"),
                    sort_dir=form.get("dir", "asc"),
                )
                self._redirect(target)
            elif path == "/categories/add":
                self._send_html(category_controller.submit_add(form))
            elif path == "/categories/edit":
                self._send_html(category_controller.submit_edit(int(form.get("category_id") or 0), form))
            elif path == "/categories/delete":
                self._redirect(category_controller.delete(int(form.get("category_id") or 0)))
            elif path == "/pledges/add":
                self._send_html(pledge_controller.submit_add(form))
            elif path == "/pledges/edit":
                self._send_html(pledge_controller.submit_edit(int(form.get("pledge_id") or 0), form))
            elif path == "/pledges/delete":
                self._redirect(pledge_controller.delete(int(form.get("pledge_id") or 0)))
            elif path == "/contracts/add":
                self._send_html(contract_controller.submit_add(form))
            elif path == "/contracts/redeem":
                self._redirect(contract_controller.redeem(int(form.get("contract_id") or 0)))
            elif path == "/contracts/mark-overdue":
                self._redirect(contract_controller.mark_overdue())
            elif path == "/contracts/delete":
                self._redirect(contract_controller.delete(int(form.get("contract_id") or 0)))
            else:
                self._send_html(render_not_found(path), status=404)

    return RequestHandler