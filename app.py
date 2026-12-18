from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from client import ClientRepository
from controllers import AddClientController, EditClientController, MainController
from model import ClientModel
from views import ClientFormView, DetailView, MainView

# Собираем MVC
repo = ClientRepository("clients.json")
model = ClientModel(repo)
main_view = MainView()
detail_view = DetailView()
form_view = ClientFormView()

main_controller = MainController(model, main_view, detail_view)
add_controller = AddClientController(model, form_view)
edit_controller = EditClientController(model, form_view)


class RequestHandler(BaseHTTPRequestHandler):
    # Обрабатывает GET-запросы
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        if parsed.path == "/":
            page = int(params.get("page", [1])[0])
            sort_by = params.get("sort", ["client_id"])[0]
            sort_dir = params.get("dir", ["asc"])[0]
            self._send_html(main_controller.show_main_page(page, sort_by, sort_dir))
        elif parsed.path == "/client":
            client_id = int(params.get("id", [0])[0])
            self._send_html(main_controller.show_client_detail(client_id))
        elif parsed.path == "/add":
            self._send_html(add_controller.show_form())
        elif parsed.path == "/edit":
            client_id = int(params.get("id", [0])[0])
            self._send_html(edit_controller.show_form(client_id))
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    # Обрабатывает POST-запросы от форм
    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        raw_data = parse_qs(body, keep_blank_values=True)
        form_data = {k: v[0] for k, v in raw_data.items()}

        if parsed.path == "/add":
            self._send_html(add_controller.submit_form(form_data))
        elif parsed.path == "/edit":
            client_id = int(form_data.get("client_id", 0))
            self._send_html(edit_controller.submit_form(client_id, form_data))
        elif parsed.path == "/delete":
            client_id = int(form_data.get("client_id", 0))
            page = int(form_data.get("page", 1))
            sort_by = form_data.get("sort", "client_id")
            sort_dir = form_data.get("dir", "asc")
            redirect_url = main_controller.delete_client(client_id, page, sort_by, sort_dir)
            self._redirect(redirect_url)
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    # Отправляет HTML-ответ в браузер
    def _send_html(self, html: str, status: int = 200) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    # Выполняет перенаправление браузера на указанный адрес
    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("localhost", 8000), RequestHandler)
    print("Сервер запущен: http://localhost:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass