import argparse
import hashlib
import json
import platform
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from .module import DEFAULT_CONFIG_PATH, NavigatorModule
from .server import create_server

RESULTS_DIR = Path(__file__).resolve().parents[1] / 'results' / 'lab11'


def build_showcase_cases():
    return [
        {
            'case': 'normal_client',
            'description': 'Обычный запрос клиента к разделу подписки',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'цена абонемента', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'ok',
        },
        {
            'case': 'multi_suggestions',
            'description': 'Запрос с тремя разными подходящими разделами (отсечение топ-k = 3)',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'когда следующая тренировка', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'ok',
        },
        {
            'case': 'role_filter_partial',
            'description': 'Смешанный запрос клиента: тренерский раздел clients исключён до отсечения топ-k',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'прогресс клиентов', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'ok',
        },
        {
            'case': 'role_trainer_allowed',
            'description': 'Тот же раздел clients для роли тренера доступен',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'клиенты', 'role': 'trainer'},
            'expected_http': 200,
            'expected_status_or_error': 'ok',
        },
        {
            'case': 'role_blocked_fallback',
            'description': 'Все совпавшие фразы относятся к тренерскому разделу clients при роли client',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'клиенты', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'fallback',
        },
        {
            'case': 'off_topic',
            'description': 'Посторонний запрос вне тематики платформы (ближайший сосед other)',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'погода завтра', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'off_topic',
        },
        {
            'case': 'word_form_no_match',
            'description': 'Известная граница словесного TF-IDF: словоформа отсутствует в словаре train',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'абонемент', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'no_match',
        },
        {
            'case': 'english_no_match',
            'description': 'Запрос на неизвестном для словаря английском языке',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'my schedule', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'no_match',
        },
        {
            'case': 'punctuation_no_match',
            'description': 'Строка только из знаков препинания (валидная длина, пустой вектор)',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': '?!...', 'role': 'client'},
            'expected_http': 200,
            'expected_status_or_error': 'no_match',
        },
        {
            'case': 'empty_query',
            'description': 'Пустая строка после удаления внешних пробелов',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': '   '},
            'expected_http': 400,
            'expected_status_or_error': 'empty_query',
        },
        {
            'case': 'query_too_long',
            'description': 'Превышение максимальной длины запроса (501 символ при лимите 500)',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'а' * 501},
            'expected_http': 400,
            'expected_status_or_error': 'query_too_long',
        },
        {
            'case': 'bad_type',
            'description': 'Число 42 вместо строки в поле text',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 42},
            'expected_http': 400,
            'expected_status_or_error': 'text_must_be_string',
        },
        {
            'case': 'invalid_role',
            'description': 'Неизвестная роль пользователя',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'расписание', 'role': 'admin'},
            'expected_http': 400,
            'expected_status_or_error': 'invalid_role',
        },
        {
            'case': 'unknown_fields',
            'description': 'Ошибочное имя поля query вместо text',
            'method': 'POST',
            'path': '/intent',
            'input': {'query': 'расписание'},
            'expected_http': 400,
            'expected_status_or_error': 'unknown_fields',
        },
        {
            'case': 'array_root',
            'description': 'JSON-массив вместо объекта верхнего уровня',
            'method': 'POST',
            'path': '/intent',
            'input': ['расписание'],
            'expected_http': 400,
            'expected_status_or_error': 'object_required',
        },
        {
            'case': 'invalid_json',
            'description': 'Синтаксически некорректный JSON в теле запроса',
            'method': 'POST',
            'path': '/intent',
            'raw_body': '{"text": "расписание"',
            'expected_http': 400,
            'expected_status_or_error': 'invalid_json',
        },
        {
            'case': 'payload_too_large',
            'description': 'Превышение лимита размера HTTP-тела (более 4096 байт)',
            'method': 'POST',
            'path': '/intent',
            'raw_body': '{"text": "' + ('б' * 2100) + '"}',
            'expected_http': 400,
            'expected_status_or_error': 'payload_too_large',
        },
        {
            'case': 'unknown_path',
            'description': 'Обращение к несуществующему маршруту',
            'method': 'POST',
            'path': '/unknown',
            'input': {'text': 'расписание'},
            'expected_http': 404,
            'expected_status_or_error': 'not_found',
        },
    ]


def send_http_case(base_url, spec):
    if 'raw_body' in spec:
        body_bytes = spec['raw_body'].encode('utf-8')
        recorded_input = {'raw_body': spec['raw_body'], 'raw_bytes_len': len(body_bytes)}
    else:
        body_bytes = json.dumps(spec['input'], ensure_ascii=False).encode('utf-8')
        recorded_input = spec['input']

    req = urllib.request.Request(
        url=f"{base_url}{spec['path']}",
        data=body_bytes,
        method=spec['method'],
        headers={'Content-Type': 'application/json; charset=utf-8'},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            http_status = resp.status
            output = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as err:
        http_status = err.code
        output = json.loads(err.read().decode('utf-8'))

    actual_tag = output.get('error') if output.get('status') == 'error' else output.get('status')
    passed = (http_status == spec['expected_http']) and (actual_tag == spec['expected_status_or_error'])
    return {
        'case': spec['case'],
        'description': spec['description'],
        'method': spec['method'],
        'path': spec['path'],
        'input': recorded_input,
        'expected': {
            'http_status': spec['expected_http'],
            'status_or_error': spec['expected_status_or_error'],
        },
        'actual': {
            'http_status': http_status,
            'status_or_error': actual_tag,
        },
        'passed': passed,
        'output': output,
    }


def file_sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def write_json(path, payload):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def run_examples(config_path=DEFAULT_CONFIG_PATH):
    httpd = create_server(host='127.0.0.1', port=0, config_path=config_path, quiet=True)
    host, port = httpd.server_address
    base_url = f'http://{host}:{port}'
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    try:
        with urllib.request.urlopen(f'{base_url}/health', timeout=5) as health_resp:
            health_data = json.loads(health_resp.read().decode('utf-8'))
        examples = [send_http_case(base_url, spec) for spec in build_showcase_cases()]
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join(timeout=5)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        'metadata': {
            'lab': 'lab11',
            'component': 'Training Territory AI Navigator minimal ML module',
            'config_id': health_data['config_id'],
            'config_hash': health_data['config_hash'],
            'model': health_data['model'],
            'model_version': health_data['model_version'],
            'data_version': health_data['data_version'],
            'train_size': health_data['train_size'],
            'vocab_size': health_data['vocab_size'],
            'prompt_template': None,
            'external_llm': None,
            'context_source': 'navigator_lab/data/intents_clean_v2.csv#train',
            'environment': {
                'python': platform.python_version(),
                'implementation': platform.python_implementation(),
                'system': platform.system(),
                'dependencies': 'stdlib',
                'command': 'python -m navigator_lab.lab11 run',
            },
        },
        'health_check': health_data,
        'all_passed': all(item['passed'] for item in examples),
        'cases_total': len(examples),
        'cases_passed': sum(1 for item in examples if item['passed']),
        'examples': examples,
    }
    examples_path = RESULTS_DIR / 'api_examples.json'
    write_json(examples_path, artifact)

    print(
        f"Модуль {health_data['model']} v{health_data['model_version']} | "
        f"данные {health_data['data_version']} (train={health_data['train_size']}, словарь={health_data['vocab_size']}) | "
        f"конфигурация {health_data['config_hash']}"
    )
    for item in examples:
        intents = [s['intent'] for s in item['output'].get('suggestions', [])]
        summary_tail = ', '.join(intents) if intents else item['actual']['status_or_error']
        mark = 'OK' if item['passed'] else 'FAIL'
        print(f"  [{mark}] {item['case']:<22} HTTP {item['actual']['http_status']}  {summary_tail}")
    print(f"Проверено сценариев: {artifact['cases_passed']}/{artifact['cases_total']}")
    print(f"  results/lab11/api_examples.json  sha256 {file_sha16(examples_path)}")
    return 0 if artifact['all_passed'] else 1


def run_single_query(text, role=None, config_path=DEFAULT_CONFIG_PATH):
    module = NavigatorModule.from_config(config_path)
    payload = {'text': text}
    if role is not None:
        payload['role'] = role
    http_status, body = module.handle_payload(payload)
    print(json.dumps({'http_status': http_status, 'output': body}, ensure_ascii=False, indent=2))
    return 0 if http_status == 200 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab11')
    sub = parser.add_subparsers(dest='command', required=True)

    run_cmd = sub.add_parser('run')
    run_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    query_cmd = sub.add_parser('query')
    query_cmd.add_argument('--text', required=True)
    query_cmd.add_argument('--role', default=None)
    query_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    serve_cmd = sub.add_parser('serve')
    serve_cmd.add_argument('--host', default=None)
    serve_cmd.add_argument('--port', type=int, default=None)
    serve_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    serve_cmd.add_argument('--open', action='store_true')

    demo_cmd = sub.add_parser('demo')
    demo_cmd.add_argument('--host', default=None)
    demo_cmd.add_argument('--port', type=int, default=None)
    demo_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    args = parser.parse_args(argv)
    if args.command == 'run':
        return run_examples(config_path=args.config)
    if args.command == 'query':
        return run_single_query(text=args.text, role=args.role, config_path=args.config)
    from .server import serve
    should_open = True if args.command == 'demo' else bool(args.open)
    serve(host=args.host, port=args.port, config_path=args.config, open_browser=should_open)
    return 0


if __name__ == '__main__':
    sys.exit(main())
