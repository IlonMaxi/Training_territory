import argparse
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .module import DEFAULT_CONFIG_PATH, ContractError, NavigatorModule, load_config
from .ui import LAB11_HTML

MAX_DRAIN_BYTES = 65536


class NavigatorHTTPServer(ThreadingHTTPServer):
    def __init__(self, server_address, module, quiet=False):
        self.module = module
        self.quiet = quiet
        super().__init__(server_address, NavigatorRequestHandler)


class NavigatorRequestHandler(BaseHTTPRequestHandler):
    server_version = 'TrainingTerritoryNavigator/1.0'

    def _send_json(self, status_code, body):
        encoded = (json.dumps(body, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_html(self, html_text):
        encoded = html_text.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        route = urlsplit(self.path).path
        if route in ('/', '/index.html'):
            self._send_html(LAB11_HTML)
            return
        if route == '/health':
            self._send_json(200, self.server.module.health())
            return
        if route == '/intent':
            err = ContractError('method_not_allowed', 'Для маршрута /intent используйте метод POST.', http_status=405)
            self._send_json(err.http_status, err.to_dict())
            return
        err = ContractError('not_found', f'Маршрут {route} не найден.', http_status=404)
        self._send_json(err.http_status, err.to_dict())

    def do_POST(self):
        route = urlsplit(self.path).path
        if route == '/health':
            err = ContractError('method_not_allowed', 'Для маршрута /health используйте метод GET.', http_status=405)
            self._send_json(err.http_status, err.to_dict())
            return
        if route != '/intent':
            self._drain_small_body()
            err = ContractError('not_found', f'Маршрут {route} не найден.', http_status=404)
            self._send_json(err.http_status, err.to_dict())
            return

        raw_length = self.headers.get('Content-Length')
        if raw_length is None:
            err = ContractError('invalid_json', 'Отсутствует заголовок Content-Length.', http_status=400)
            self._send_json(err.http_status, err.to_dict())
            return
        try:
            length = int(raw_length)
            if length < 0:
                raise ValueError
        except ValueError:
            err = ContractError('invalid_json', 'Некорректный заголовок Content-Length.', http_status=400)
            self._send_json(err.http_status, err.to_dict())
            return

        limit = self.server.module.max_body_bytes
        if length > limit:
            if length <= MAX_DRAIN_BYTES:
                self.rfile.read(length)
            else:
                self.close_connection = True
            err = ContractError(
                'payload_too_large',
                f'Размер тела запроса ({length} байт) превышает лимит {limit} байт.',
                http_status=400,
            )
            self._send_json(err.http_status, err.to_dict())
            return

        raw_bytes = self.rfile.read(length)
        status_code, response_body = self.server.module.handle_raw_bytes(raw_bytes)
        self._send_json(status_code, response_body)

    def _drain_small_body(self):
        raw_length = self.headers.get('Content-Length')
        if raw_length is None:
            return
        try:
            length = int(raw_length)
        except ValueError:
            return
        if 0 < length <= MAX_DRAIN_BYTES:
            self.rfile.read(length)
        elif length > MAX_DRAIN_BYTES:
            self.close_connection = True

    def log_message(self, fmt, *args):
        if not self.server.quiet:
            super().log_message(fmt, *args)


def create_server(host=None, port=None, config_path=DEFAULT_CONFIG_PATH, quiet=False):
    cfg = load_config(config_path)
    bind_host = host if host is not None else str(cfg.get('host', '127.0.0.1'))
    bind_port = int(port if port is not None else cfg.get('port', 8765))
    module = NavigatorModule.from_config(config_path)
    return NavigatorHTTPServer((bind_host, bind_port), module, quiet=quiet)


def serve(host=None, port=None, config_path=DEFAULT_CONFIG_PATH, open_browser=False):
    httpd = create_server(host=host, port=port, config_path=config_path, quiet=False)
    actual_host, actual_port = httpd.server_address
    url = f'http://{actual_host}:{actual_port}/'
    info = httpd.module.health()
    print(
        f"Сервер навигатора запущен: {url} "
        f"(модель {info['model']} v{info['model_version']}, данные {info['data_version']}, "
        f"конфигурация {info['config_hash']})"
    )
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\nСервер остановлен.')
    finally:
        httpd.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab11.server')
    parser.add_argument('--host', default=None)
    parser.add_argument('--port', type=int, default=None)
    parser.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args(argv)
    serve(host=args.host, port=args.port, config_path=args.config, open_browser=args.open)


if __name__ == '__main__':
    sys.exit(main())
