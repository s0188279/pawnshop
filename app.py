from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from client import ClientRepository
from controllers import MainController
from model import ClientModel
from views import DetailView, MainView

# Собираем MVC (можешь подставить свой clients.json или настройки БД)
repo = ClientRepository("clients.json")
model = ClientModel(repo)
main_view = MainView()
detail_view = DetailView()
main_controller = MainController(model, main_view, detail_view)


class RequestHandler(BaseHTTPRequestHandler):
    # Обрабатываем GET-запросы и сразу передаем в контроллер
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path == "/":
            page = int(params.get("page", [1])[0])
            html = main_controller.show_main_page(page)
            self._send_html(html)
        elif parsed.path == "/client":
            client_id = int(params.get("id", [0])[0])
            html = main_controller.show_client_detail(client_id)
            self._send_html(html)
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    # Отправляем HTML в браузер
    def _send_html(self, html: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))


if __name__ == "__main__":
    server = HTTPServer(("localhost", 8000), RequestHandler)
    print("Сервер запущен: http://localhost:8000")
    server.serve_forever()