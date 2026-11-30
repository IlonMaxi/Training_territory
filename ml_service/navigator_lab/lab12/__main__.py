import argparse
import hashlib
import json
import platform
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from ..data import data_hash
from .module import DEFAULT_CONFIG_PATH, ContractError, KnowledgeNavigatorModule
from .server import create_server

RESULTS_DIR = Path(__file__).resolve().parents[1] / 'results' / 'lab12'


def http_json(base_url, method, path, payload=None):
    body_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
    headers = {'Content-Type': 'application/json; charset=utf-8'} if body_bytes is not None else {}
    req = urllib.request.Request(f'{base_url}{path}', data=body_bytes, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode('utf-8'))


def file_sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def write_json(path, payload):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def build_hitl_scenarios():
    return [
        {
            'scenario': 'lexicon_synonym_match',
            'description': 'Словарь v1.0 связывает словоформу «абонемент» с каноническим «абонемента» и помечает карточку lexicon_normalized',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'абонемент', 'role': 'client'},
            'expected_http': 200,
            'expected_status': 'ok',
        },
        {
            'scenario': 'lexicon_nutrition_match',
            'description': 'Словарь v1.0 раскрывает «питание и бжу» для клиента в раздел nutrition',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'питание и бжу', 'role': 'client'},
            'expected_http': 200,
            'expected_status': 'ok',
        },
        {
            'scenario': 'lexicon_plus_role_fallback',
            'description': 'Словарь связывает «подопечные» с «клиенты», но ролевой фильтр K1 скрывает тренерский раздел от клиента',
            'method': 'POST',
            'path': '/intent',
            'input': {'text': 'подопечные', 'role': 'client'},
            'expected_http': 200,
            'expected_status': 'fallback',
        },
        {
            'scenario': 'select_confirmed_by_client',
            'description': 'Клиент подтверждает предложенный раздел subscription (select -> recorded)',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'request_id': 'req-demo-select',
                'record_id': 'Q184',
                'action': 'select',
                'actor_role': 'client',
                'selected_intent': 'subscription',
            },
            'expected_http': 200,
            'expected_status': 'recorded',
        },
        {
            'scenario': 'reject_to_manual_menu',
            'description': 'Клиент отклоняет неподходящие подсказки и получает объяснимый переход в manual_menu (reject -> recorded)',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'request_id': 'req-demo-reject',
                'record_id': 'Q047',
                'action': 'reject',
                'actor_role': 'client',
                'note': 'искал расписание занятий, а не график веса',
            },
            'expected_http': 200,
            'expected_status': 'recorded',
        },
        {
            'scenario': 'correct_unverified_rule_violation',
            'description': 'Пример 1 (исправление): клиент предлагает сменить метку Q012 («как приготовить борщ») с other на nutrition -> pending_review без автообучения',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'request_id': 'req-demo-correct-1',
                'record_id': 'Q012',
                'action': 'correct',
                'actor_role': 'client',
                'proposed_intent': 'nutrition',
                'note': 'хочу открыть раздел питания по запросу рецепта супа',
            },
            'expected_http': 200,
            'expected_status': 'pending_review',
        },
        {
            'scenario': 'escalate_ambiguous_record',
            'description': 'Пример 2 (эскалация): клиент отправляет спорную эталонную запись Q234 («рейтинг тренера») на проверку куратору -> pending_review',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'request_id': 'req-demo-escalate-1',
                'record_id': 'Q234',
                'action': 'escalate',
                'actor_role': 'client',
                'note': 'неочевидно, относится запрос к профилю тренера или к разделу отзывов',
            },
            'expected_http': 200,
            'expected_status': 'pending_review',
        },
        {
            'scenario': 'forbidden_role_selection',
            'description': 'Попытка клиента подтвердить закрытый тренерский раздел clients отклоняется фильтром полномочий (HTTP 403)',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'request_id': 'req-demo-forbidden',
                'record_id': 'Q308',
                'action': 'select',
                'actor_role': 'client',
                'selected_intent': 'clients',
            },
            'expected_http': 403,
            'expected_status': 'role_forbidden',
        },
        {
            'scenario': 'curator_role_not_accepted_without_auth',
            'description': 'Передача ответственной роли curator через неаутентифицированный клиентский API отклоняется (HTTP 400)',
            'method': 'POST',
            'path': '/feedback',
            'input': {
                'record_id': 'Q234',
                'action': 'escalate',
                'actor_role': 'curator',
            },
            'expected_http': 400,
            'expected_status': 'invalid_actor_role',
        },
    ]


def run_hitl_demo(config_path=DEFAULT_CONFIG_PATH):
    httpd = create_server(host='127.0.0.1', port=0, config_path=config_path, quiet=True)
    httpd.module.reset_feedback_log()
    data_sha_before = data_hash(httpd.module.data_path)
    lexicon_sha_before = file_sha16(httpd.module.lexicon_path)

    host, port = httpd.server_address
    base_url = f'http://{host}:{port}'
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    try:
        _, health_before = http_json(base_url, 'GET', '/health')
        steps = []
        for spec in build_hitl_scenarios():
            http_code, body = http_json(base_url, spec['method'], spec['path'], spec['input'])
            actual_tag = body.get('error') if body.get('status') == 'error' else body.get('status')
            passed = (http_code == spec['expected_http']) and (actual_tag == spec['expected_status'])
            steps.append({
                'scenario': spec['scenario'],
                'description': spec['description'],
                'method': spec['method'],
                'path': spec['path'],
                'input': spec['input'],
                'expected': {'http_status': spec['expected_http'], 'status_or_error': spec['expected_status']},
                'actual': {'http_status': http_code, 'status_or_error': actual_tag},
                'passed': passed,
                'output': body,
            })
        _, feedback_state = http_json(base_url, 'GET', '/feedback')
        _, check_q012_after = http_json(base_url, 'POST', '/intent', {'text': 'как приготовить борщ', 'role': 'client'})
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join(timeout=5)

    data_sha_after = data_hash(httpd.module.data_path)
    lexicon_sha_after = file_sha16(httpd.module.lexicon_path)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        'metadata': {
            'lab': 'lab12',
            'component': 'Training Territory AI Navigator - Knowledge Layer & HITL',
            'config_id': health_before['config_id'],
            'config_hash': health_before['config_hash'],
            'model': health_before['model'],
            'model_version': health_before['model_version'],
            'data_version': health_before['data_version'],
            'lexicon_version': health_before['lexicon_version'],
            'lexicon_hash': health_before['lexicon_hash'],
            'environment': {
                'python': platform.python_version(),
                'implementation': platform.python_implementation(),
                'system': platform.system(),
                'dependencies': 'stdlib',
                'command': 'python -m navigator_lab.lab12 run',
            },
        },
        'integrity_checks': {
            'data_sha_before': data_sha_before,
            'data_sha_after': data_sha_after,
            'data_unchanged': data_sha_before == data_sha_after,
            'lexicon_sha_before': lexicon_sha_before,
            'lexicon_sha_after': lexicon_sha_after,
            'lexicon_unchanged': lexicon_sha_before == lexicon_sha_after,
            'q012_status_after_unapproved_correction': check_q012_after['status'],
        },
        'all_passed': all(s['passed'] for s in steps) and (data_sha_before == data_sha_after) and (check_q012_after['status'] == 'off_topic'),
        'scenarios': steps,
        'runtime_feedback_log': feedback_state,
    }
    examples_path = RESULTS_DIR / 'feedback_examples.json'
    write_json(examples_path, artifact)

    print(
        f"Модуль {health_before['model']} v{health_before['model_version']} | "
        f"словарь v{health_before['lexicon_version']} ({health_before['lexicon_hash']}) | "
        f"данные {health_before['data_version']}"
    )
    for item in steps:
        mark = 'OK' if item['passed'] else 'FAIL'
        print(f"  [{mark}] {item['scenario']:<36} HTTP {item['actual']['http_status']}  {item['actual']['status_or_error']}")
    print(
        f"Журнал обратной связи: всего {feedback_state['total_events']}, "
        f"recorded={feedback_state['recorded']}, pending_review={feedback_state['pending_review']}, "
        f"данные неизменны={artifact['integrity_checks']['data_unchanged']}"
    )
    print(f"  results/lab12/feedback_examples.json  sha256 {file_sha16(examples_path)}")
    return 0 if artifact['all_passed'] else 1


def run_query_cli(text, role=None, config_path=DEFAULT_CONFIG_PATH):
    module = KnowledgeNavigatorModule.from_config(config_path)
    payload = {'text': text}
    if role is not None:
        payload['role'] = role
    try:
        out = {'http_status': 200, 'output': module.evaluate(payload)}
    except ContractError as exc:
        out = {'http_status': exc.http_status, 'output': exc.to_dict()}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out['http_status'] == 200 else 1


def run_feedback_cli(args):
    module = KnowledgeNavigatorModule.from_config(args.config)
    payload = {'action': args.action, 'actor_role': args.actor_role}
    if args.request_id is not None:
        payload['request_id'] = args.request_id
    if args.record_id is not None:
        payload['record_id'] = args.record_id
    if args.selected_intent is not None:
        payload['selected_intent'] = args.selected_intent
    if args.proposed_intent is not None:
        payload['proposed_intent'] = args.proposed_intent
    if args.note is not None:
        payload['note'] = args.note
    try:
        out = {'http_status': 200, 'output': module.record_feedback(payload)}
    except ContractError as exc:
        out = {'http_status': exc.http_status, 'output': exc.to_dict()}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out['http_status'] == 200 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab12')
    sub = parser.add_subparsers(dest='command', required=True)

    run_cmd = sub.add_parser('run')
    run_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    query_cmd = sub.add_parser('query')
    query_cmd.add_argument('--text', required=True)
    query_cmd.add_argument('--role', default=None)
    query_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    fb_cmd = sub.add_parser('feedback')
    fb_cmd.add_argument('--action', required=True)
    fb_cmd.add_argument('--actor-role', required=True)
    fb_cmd.add_argument('--request-id', default=None)
    fb_cmd.add_argument('--record-id', default=None)
    fb_cmd.add_argument('--selected-intent', default=None)
    fb_cmd.add_argument('--proposed-intent', default=None)
    fb_cmd.add_argument('--note', default=None)
    fb_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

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
        return run_hitl_demo(config_path=args.config)
    if args.command == 'query':
        return run_query_cli(text=args.text, role=args.role, config_path=args.config)
    if args.command == 'feedback':
        return run_feedback_cli(args)
    from .server import serve
    should_open = True if args.command == 'demo' else bool(args.open)
    serve(host=args.host, port=args.port, config_path=args.config, open_browser=should_open)
    return 0


if __name__ == '__main__':
    sys.exit(main())
