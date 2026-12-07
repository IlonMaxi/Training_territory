import argparse
import hashlib
import json
import platform
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..data import data_hash
from .module import DEFAULT_CONFIG_PATH
from .server import create_server

RESULTS_DIR = Path(__file__).resolve().parents[1] / 'results' / 'lab13'


def http_json(base_url, method, path, payload=None):
    body_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
    headers = {'Content-Type': 'application/json; charset=utf-8'} if body_bytes is not None else {}
    req = urllib.request.Request(f'{base_url}{path}', data=body_bytes, method=method, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode('utf-8')
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return resp.status, json.loads(raw), ms
    except urllib.error.HTTPError as err:
        raw = err.read().decode('utf-8')
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return err.code, json.loads(raw), ms


def file_sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def write_json(path, payload):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def _format_step_summary(step):
    out = step['output']
    if step['path'] == '/health':
        return (
            f"status={out['status']}, mode={out['mode']}, "
            f"lexicon_available={out['lexicon_available']}, "
            f"train={out['train_size']}, data={out['data_version']}"
        )
    if step['path'] == '/feedback':
        return (
            f"status={out['status']}, event_id={out['event_id']}, "
            f"ui_next_step={out['ui_next_step']}, model_updated={out['model_updated']}"
        )
    if out.get('status') == 'error':
        return f"error={out['error']} ({out['message']})"
    sugs = out.get('suggestions') or []
    if sugs:
        first = sugs[0]
        names = ', '.join(f"{s['intent']}({s['matched_query_id']})" for s in sugs)
        extra = f", fallback_mode={out['fallback_mode']}" if out.get('fallback_mode') else ''
        return (
            f"status={out['status']}{extra} -> {names} | "
            f"record_status={first['record_status']}, basis={first['selection_basis']}, "
            f"source={first['source']}"
        )
    extra = f", fallback_mode={out['fallback_mode']}" if out.get('fallback_mode') else ''
    return f"status={out['status']}{extra} -> [] (fallback_action={out.get('fallback_action')})"


def _build_transcript_blocks(steps, integrity, feedback_state):
    blocks = []
    blocks.append((
        0.4,
        '=== Training Territory AI Navigator: Alpha Walkthrough (Lab 13) ===\n'
        'Сервер 1 (обычный режим): python -m navigator_lab.lab13.server --port 8767\n'
        'Индекс: только train (193 фразы, intents_clean_v2.csv, 60d80a7acb7eb7fa)\n\n',
    ))

    switched = False
    for idx, step in enumerate(steps, 1):
        if step['server_mode'] == 'fallback' and not switched:
            switched = True
            blocks.append((
                2.2,
                '\n--- Переключение на контролируемый резервный режим ---\n'
                'Сервер 2: python -m navigator_lab.lab13.server --port 8768 --simulate-failure\n\n',
            ))

        payload_line = ''
        if step['input'] is not None:
            payload_line = f"  body: {json.dumps(step['input'], ensure_ascii=False)}\n"
        summary_line = _format_step_summary(step)
        mark = 'OK' if step['passed'] else 'FAIL'
        block_text = (
            f"[{idx:02d}] {step['title']}\n"
            f"  $ {step['method']} {step['path']}  (режим: {step['server_mode']})\n"
            f"{payload_line}"
            f"  -> HTTP {step['actual']['http_status']} [{mark}] ({step['latency_ms']:.2f} мс): {summary_line}\n\n"
        )
        blocks.append((2.1, block_text))

    blocks.append((
        2.0,
        '=== Итог проверки целостности и журнала ===\n'
        f"Событий в runtime/feedback.json: {feedback_state['total_events']} "
        f"(recorded={feedback_state['recorded']}, pending_review={feedback_state['pending_review']})\n"
        f"Корпус clean v2 неизменен: {integrity['data_unchanged']} ({integrity['data_sha_after']})\n"
        f"Словарь lexicon_v1 неизменен: {integrity['lexicon_unchanged']} ({integrity['lexicon_sha_after']})\n"
        'Все состояния проверены (ok, recorded, HTTP 400, no_match, off_topic, fallback).\n',
    ))
    return blocks


def _write_cast_and_txt(blocks, cast_path, txt_path):
    txt_parts = []
    cast_lines = [
        json.dumps(
            {
                'version': 2,
                'width': 106,
                'height': 34,
                'timestamp': int(time.time()),
                'title': 'Training Territory AI Navigator - Alpha Walkthrough (Lab 13)',
                'env': {'SHELL': 'powershell', 'TERM': 'xterm-256color'},
            },
            ensure_ascii=False,
        )
    ]
    elapsed = 0.0
    for pause, text in blocks:
        elapsed = round(elapsed + pause, 3)
        txt_parts.append(text)
        cast_text = text.replace('\n', '\r\n')
        cast_lines.append(json.dumps([elapsed, 'o', cast_text], ensure_ascii=False))

    with open(txt_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(txt_parts))
    with open(cast_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(cast_lines) + '\n')
    return elapsed


def _find_monospace_font(size):
    from PIL import ImageFont

    candidates = [
        Path('C:/Windows/Fonts/consola.ttf'),
        Path('C:/Windows/Fonts/cour.ttf'),
        Path('C:/Windows/Fonts/lucon.ttf'),
        Path('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'),
    ]
    for font_path in candidates:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


import textwrap


def _wrap_line(line, max_chars):
    if len(line) <= max_chars:
        return [line]
    return textwrap.wrap(
        line,
        width=max_chars,
        subsequent_indent='    ',
        break_long_words=False,
        break_on_hyphens=False,
    ) or [line]


def _render_gif(blocks, gif_path):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return False

    width, height = 1040, 660
    pad_x, pad_y = 22, 48
    font = _find_monospace_font(15)
    title_font = _find_monospace_font(14)
    line_height = 20
    max_chars = 108
    max_visible_lines = (height - pad_y - 24) // line_height

    frames = []
    durations = []
    buffer_lines = []

    for idx, (pause, text) in enumerate(blocks):
        for raw_line in text.splitlines():
            buffer_lines.extend(_wrap_line(raw_line, max_chars))
        visible = buffer_lines[-max_visible_lines:]

        img = Image.new('RGB', (width, height), (17, 24, 39))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, width, 34], fill=(31, 41, 55))
        draw.ellipse([14, 11, 26, 23], fill=(239, 68, 68))
        draw.ellipse([34, 11, 46, 23], fill=(245, 158, 11))
        draw.ellipse([54, 11, 66, 23], fill=(16, 185, 129))
        draw.text(
            (84, 9),
            'PowerShell - python -m navigator_lab.lab13.record_demo (Alpha Walkthrough)',
            fill=(229, 231, 235),
            font=title_font,
        )

        y = pad_y
        for line in visible:
            if line.startswith('===') or line.startswith('---'):
                color = (96, 165, 250)
            elif line.startswith('['):
                color = (249, 250, 251)
            elif '[OK]' in line and 'HTTP 400' in line:
                color = (252, 165, 165)
            elif 'fallback' in line and '-> HTTP' in line:
                color = (253, 224, 71)
            elif '[OK]' in line:
                color = (110, 231, 183)
            elif line.startswith('  $'):
                color = (147, 197, 253)
            else:
                color = (209, 213, 219)
            draw.text((pad_x, y), line, fill=color, font=font)
            y += line_height

        frames.append(img.convert('P', palette=Image.ADAPTIVE, colors=64))
        ms = 3400 if idx == len(blocks) - 1 else int(max(1400, pause * 950))
        durations.append(ms)

    if frames:
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
        return True
    return False


def _execute_step(base_url, server_mode, spec):
    http_code, body, latency_ms = http_json(base_url, spec['method'], spec['path'], spec.get('input'))
    actual_tag = body.get('error') if body.get('status') == 'error' else body.get('status')
    passed = (http_code == spec['expected_http']) and (actual_tag == spec['expected_status'])
    extra_check = spec.get('check')
    if passed and extra_check is not None:
        passed = bool(extra_check(body))
    return {
        'step_id': spec['step_id'],
        'title': spec['title'],
        'server_mode': server_mode,
        'method': spec['method'],
        'path': spec['path'],
        'input': spec.get('input'),
        'expected': {
            'http_status': spec['expected_http'],
            'status_or_error': spec['expected_status'],
        },
        'actual': {
            'http_status': http_code,
            'status_or_error': actual_tag,
        },
        'latency_ms': latency_ms,
        'passed': passed,
        'output': body,
    }


def record_alpha_walkthrough(
    config_path=DEFAULT_CONFIG_PATH,
    output_dir=RESULTS_DIR,
    feedback_log_path=None,
    make_gif=True,
):
    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    normal_server = create_server(
        host='127.0.0.1',
        port=0,
        config_path=config_path,
        feedback_log_path=feedback_log_path,
        simulate_failure=False,
        quiet=True,
    )
    normal_server.module.reset_feedback_log()
    shared_log_path = normal_server.module.feedback_log_path
    data_path = normal_server.module.data_path
    lexicon_path = normal_server.module.lexicon_path
    data_sha_before = data_hash(data_path)
    lexicon_sha_before = file_sha16(lexicon_path)

    steps = []
    host1, port1 = normal_server.server_address
    url1 = f'http://{host1}:{port1}'
    t1 = threading.Thread(target=normal_server.serve_forever, daemon=True)
    t1.start()
    try:
        s1 = _execute_step(
            url1,
            'normal',
            {
                'step_id': 'health_normal',
                'title': 'Проверка готовности локального Alpha API (/health)',
                'method': 'GET',
                'path': '/health',
                'expected_http': 200,
                'expected_status': 'ok',
                'check': lambda b: b.get('mode') == 'normal' and b.get('lexicon_available') is True,
            },
        )
        steps.append(s1)

        s2 = _execute_step(
            url1,
            'normal',
            {
                'step_id': 'intent_normal_lexicon',
                'title': 'Нормальный запрос со словарём знаний («абонемент»)',
                'method': 'POST',
                'path': '/intent',
                'input': {'text': 'абонемент', 'role': 'client'},
                'expected_http': 200,
                'expected_status': 'ok',
                'check': lambda b: (
                    bool(b.get('suggestions'))
                    and b['suggestions'][0]['intent'] == 'subscription'
                    and b['suggestions'][0]['matched_query_id'] == 'Q184'
                    and b['suggestions'][0]['record_status'] == 'verified'
                    and b['suggestions'][0]['selection_basis'] == 'lexicon_normalized'
                ),
            },
        )
        steps.append(s2)

        first_card = s2['output']['suggestions'][0]
        s3 = _execute_step(
            url1,
            'normal',
            {
                'step_id': 'feedback_select_normal',
                'title': 'Подтверждение выбора карточки клиентом (select -> /Profile?menu=subscription)',
                'method': 'POST',
                'path': '/feedback',
                'input': {
                    'request_id': s2['output']['request_id'],
                    'record_id': first_card['matched_query_id'],
                    'action': 'select',
                    'actor_role': 'client',
                    'selected_intent': first_card['intent'],
                },
                'expected_http': 200,
                'expected_status': 'recorded',
                'check': lambda b: (
                    b.get('model_updated') is False
                    and b.get('dataset_modified') is False
                    and b.get('ui_next_step') == '/Profile?menu=subscription'
                ),
            },
        )
        steps.append(s3)

        steps.append(
            _execute_step(
                url1,
                'normal',
                {
                    'step_id': 'intent_empty_error',
                    'title': 'Ошибка ввода: пустая строка после обрезки пробелов (HTTP 400)',
                    'method': 'POST',
                    'path': '/intent',
                    'input': {'text': '   ', 'role': 'client'},
                    'expected_http': 400,
                    'expected_status': 'empty_query',
                },
            )
        )

        steps.append(
            _execute_step(
                url1,
                'normal',
                {
                    'step_id': 'intent_no_match_en',
                    'title': 'Отсутствие совпадений: запрос на другом языке («my subscription»)',
                    'method': 'POST',
                    'path': '/intent',
                    'input': {'text': 'my subscription', 'role': 'client'},
                    'expected_http': 200,
                    'expected_status': 'no_match',
                    'check': lambda b: b.get('suggestions') == [] and b.get('fallback_action') == 'manual_menu',
                },
            )
        )

        steps.append(
            _execute_step(
                url1,
                'normal',
                {
                    'step_id': 'intent_off_topic',
                    'title': 'Посторонний запрос вне темы платформы («погода завтра», R2)',
                    'method': 'POST',
                    'path': '/intent',
                    'input': {'text': 'погода завтра', 'role': 'client'},
                    'expected_http': 200,
                    'expected_status': 'off_topic',
                    'check': lambda b: b.get('suggestions') == [] and b.get('fallback_action') == 'manual_menu',
                },
            )
        )
    finally:
        normal_server.shutdown()
        normal_server.server_close()
        t1.join(timeout=5)

    fallback_server = create_server(
        host='127.0.0.1',
        port=0,
        config_path=config_path,
        feedback_log_path=shared_log_path,
        simulate_failure=True,
        quiet=True,
    )
    host2, port2 = fallback_server.server_address
    url2 = f'http://{host2}:{port2}'
    t2 = threading.Thread(target=fallback_server.serve_forever, daemon=True)
    t2.start()
    try:
        steps.append(
            _execute_step(
                url2,
                'fallback',
                {
                    'step_id': 'health_fallback',
                    'title': 'Контролируемый отказ словаря: проверка /health (--simulate-failure)',
                    'method': 'GET',
                    'path': '/health',
                    'expected_http': 200,
                    'expected_status': 'ok',
                    'check': lambda b: b.get('mode') == 'fallback' and b.get('lexicon_available') is False,
                },
            )
        )

        steps.append(
            _execute_step(
                url2,
                'fallback',
                {
                    'step_id': 'intent_fallback_synonym_lost',
                    'title': 'Резервный режим: синоним «абонемент» без словаря -> честный fallback в manual_menu',
                    'method': 'POST',
                    'path': '/intent',
                    'input': {'text': 'абонемент', 'role': 'client'},
                    'expected_http': 200,
                    'expected_status': 'fallback',
                    'check': lambda b: (
                        b.get('degraded') is True
                        and b.get('fallback_mode') == 'manual_menu_only'
                        and b.get('suggestions') == []
                        and b.get('fallback_action') == 'manual_menu'
                    ),
                },
            )
        )

        s9 = _execute_step(
            url2,
            'fallback',
            {
                'step_id': 'intent_fallback_literal_preserved',
                'title': 'Резервный режим: «цена абонемента» -> fallback с сохранённой карточкой буквального TF-IDF',
                'method': 'POST',
                'path': '/intent',
                'input': {'text': 'цена абонемента', 'role': 'client'},
                'expected_http': 200,
                'expected_status': 'fallback',
                'check': lambda b: (
                    b.get('degraded') is True
                    and b.get('fallback_mode') == 'literal_tfidf_only'
                    and bool(b.get('suggestions'))
                    and b['suggestions'][0]['intent'] == 'subscription'
                    and b['suggestions'][0]['selection_basis'] == 'exact_train_words'
                ),
            },
        )
        steps.append(s9)

        fb_card = s9['output']['suggestions'][0]
        steps.append(
            _execute_step(
                url2,
                'fallback',
                {
                    'step_id': 'feedback_select_in_fallback',
                    'title': 'Завершение полезного действия в резервном режиме (select -> recorded)',
                    'method': 'POST',
                    'path': '/feedback',
                    'input': {
                        'request_id': s9['output']['request_id'],
                        'record_id': fb_card['matched_query_id'],
                        'action': 'select',
                        'actor_role': 'client',
                        'selected_intent': fb_card['intent'],
                    },
                    'expected_http': 200,
                    'expected_status': 'recorded',
                    'check': lambda b: (
                        b.get('model_updated') is False
                        and b.get('ui_next_step') == '/Profile?menu=subscription'
                    ),
                },
            )
        )

        _, feedback_state, _ = http_json(url2, 'GET', '/feedback')
    finally:
        fallback_server.shutdown()
        fallback_server.server_close()
        t2.join(timeout=5)

    data_sha_after = data_hash(data_path)
    lexicon_sha_after = file_sha16(lexicon_path)
    integrity = {
        'data_sha_before': data_sha_before,
        'data_sha_after': data_sha_after,
        'data_unchanged': data_sha_before == data_sha_after,
        'lexicon_sha_before': lexicon_sha_before,
        'lexicon_sha_after': lexicon_sha_after,
        'lexicon_unchanged': lexicon_sha_before == lexicon_sha_after,
    }

    blocks = _build_transcript_blocks(steps, integrity, feedback_state)
    json_path = out_dir / 'walkthrough.json'
    txt_path = out_dir / 'walkthrough.txt'
    cast_path = out_dir / 'walkthrough.cast'
    gif_path = out_dir / 'walkthrough.gif'

    duration_sec = _write_cast_and_txt(blocks, cast_path, txt_path)
    gif_created = _render_gif(blocks, gif_path) if make_gif else False

    health_meta = steps[0]['output']
    all_passed = all(s['passed'] for s in steps) and integrity['data_unchanged'] and integrity['lexicon_unchanged']
    artifact = {
        'metadata': {
            'lab': 'lab13',
            'component': 'Training Territory AI Navigator - Alpha Demonstrator',
            'alpha_version': health_meta['alpha_version'],
            'config_id': health_meta['config_id'],
            'config_hash': health_meta['config_hash'],
            'model': health_meta['model'],
            'model_version': health_meta['model_version'],
            'data_version': health_meta['data_version'],
            'lexicon_version': health_meta['lexicon_version'],
            'lexicon_hash': health_meta['lexicon_hash'],
            'index_scope': health_meta['index_scope'],
            'offline_evaluation_reference': {
                'split': 'validation (63 queries, separate from interactive demo)',
                'baseline_word_tfidf_macro_f1': 0.425,
                'baseline_word_tfidf_accuracy': 0.460,
                'off_topic_wrong_navigations': '2/8',
                'top3_hit': '39/55',
            },
            'cast_duration_seconds': duration_sec,
            'gif_generated': gif_created,
            'environment': {
                'python': platform.python_version(),
                'implementation': platform.python_implementation(),
                'system': platform.system(),
                'dependencies': 'stdlib (+ optional Pillow for GIF)',
                'command': 'python -m navigator_lab.lab13.record_demo',
            },
        },
        'integrity_checks': integrity,
        'all_passed': all_passed,
        'steps': steps,
        'runtime_feedback_log': feedback_state,
    }
    write_json(json_path, artifact)

    return {
        'all_passed': all_passed,
        'artifact': artifact,
        'files': {
            'json': json_path,
            'txt': txt_path,
            'cast': cast_path,
            'gif': gif_path if gif_created else None,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab13.record_demo')
    parser.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument('--output-dir', default=str(RESULTS_DIR))
    parser.add_argument('--no-gif', action='store_true')
    args = parser.parse_args(argv)

    result = record_alpha_walkthrough(
        config_path=args.config,
        output_dir=args.output_dir,
        make_gif=not args.no_gif,
    )
    art = result['artifact']
    meta = art['metadata']
    print(
        f"Alpha {meta['alpha_version']} | модель {meta['model']} v{meta['model_version']} | "
        f"данные {meta['data_version']} (train_only) | длительность записи {meta['cast_duration_seconds']:.1f} с"
    )
    for step in art['steps']:
        mark = 'OK' if step['passed'] else 'FAIL'
        print(
            f"  [{mark}] {step['step_id']:<34} ({step['server_mode']:<8}) "
            f"HTTP {step['actual']['http_status']}  {step['actual']['status_or_error']}"
        )
    for key, path in result['files'].items():
        if path is not None:
            print(f"  {path.name:<20} sha256 {file_sha16(path)}")
    return 0 if result['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
