import hashlib
import json
from pathlib import Path
import platform
import re
import tempfile

from ..data import DATA_VERSION, data_hash
from ..lab13.module import AlphaNavigatorModule, DEFAULT_CONFIG_PATH, load_config

LAB_DIR = Path(__file__).resolve().parent
LAB13_DIR = LAB_DIR.parent / 'lab13'
RESULTS_DIR = LAB_DIR.parent / 'results' / 'lab15'
PILOT_WALKTHROUGH_PATH = RESULTS_DIR / 'pilot_walkthrough.json'
PILOT_SUMMARY_PATH = RESULTS_DIR / 'lab15_summary.json'


def file_sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def _extract_manual_section_intents(ui_text, role):
    pattern = rf'{role}:\s*\[(.*?)\]'
    match = re.search(pattern, ui_text, flags=re.DOTALL)
    if not match:
        return []
    return re.findall(r"intent:\s*'([^']+)'", match.group(1))


def inspect_ui_gaps(config_path=DEFAULT_CONFIG_PATH, ui_path=None, module_path=None):
    cfg = load_config(config_path)
    ui_file = Path(ui_path) if ui_path else (LAB13_DIR / 'ui.py')
    mod_file = Path(module_path) if module_path else (LAB13_DIR / 'module.py')
    ui_text = ui_file.read_text(encoding='utf-8')
    mod_text = mod_file.read_text(encoding='utf-8')

    allowed_client = sorted(
        intent for intent, meta in cfg['destinations'].items() if 'client' in meta['roles']
    )
    allowed_trainer = sorted(
        intent for intent, meta in cfg['destinations'].items() if 'trainer' in meta['roles']
    )
    ui_client = _extract_manual_section_intents(ui_text, 'client')
    ui_trainer = _extract_manual_section_intents(ui_text, 'trainer')

    missing_client = sorted(set(allowed_client) - set(ui_client))
    missing_trainer = sorted(set(allowed_trainer) - set(ui_trainer))

    no_match_block = re.search(r"elif result\['status'\] == 'no_match':(.*?)elif", mod_text, flags=re.DOTALL)
    no_match_text = no_match_block.group(1) if no_match_block else ''

    return {
        'ui_file': str(ui_file.relative_to(LAB_DIR.parent)),
        'module_file': str(mod_file.relative_to(LAB_DIR.parent)),
        'allowed_client_count': len(allowed_client),
        'ui_manual_client_count': len(ui_client),
        'missing_manual_client_intents': missing_client,
        'allowed_trainer_count': len(allowed_trainer),
        'ui_manual_trainer_count': len(ui_trainer),
        'missing_manual_trainer_intents': missing_trainer,
        'exposes_raw_score_label': 'Косинусное сходство:' in ui_text,
        'exposes_verified_badge': 'Допуск: ${s.record_status}' in ui_text,
        'has_correct_button_in_ui': "action: 'correct'" in ui_text,
        'has_reject_button_in_ui': "action: 'reject'" in ui_text,
        'no_match_mentions_russian_only': ('русск' in no_match_text.lower()),
        'no_match_mentions_typos': ('опечат' in no_match_text.lower()),
    }


def build_pilot_sessions():
    return [
        {
            'session_id': 'U1',
            'role': 'client',
            'profile': 'Клиент с опытом онлайн-записи и продления абонемента в фитнес-приложениях',
            'is_simulated': True,
            'tasks': [
                {
                    'task_id': 'T1',
                    'goal': 'Найти раздел продления абонемента, объяснить карточку и подтвердить переход',
                    'query': 'абонемент',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'subscription',
                        'record_id': 'Q184',
                    },
                    'simulated_duration_sec': 145,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': 'O1',
                    'observation': 'В карточке subscription (Q184) увидел подпись «Косинусное сходство: 0.707107» и в вопросе после T1 предположил, что 0,707107 означает 71% вероятности правильного раздела.',
                    'interpretation': 'Числовое косинусное сходство воспринимается как вероятность уверенности модели и требует понятной подписи или скрытия на основной карточке.',
                },
                {
                    'task_id': 'T2',
                    'goal': 'Обработать посторонний запрос и перейти в нужный раздел через ручное меню',
                    'query': 'погода завтра',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'subscription',
                        'note': 'выбор раздела через штатное ручное меню',
                    },
                    'simulated_duration_sec': 95,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': None,
                    'observation': 'При статусе off_topic сразу перешёл к ручному меню и выбрал «Подписка и оплата» без подсказок.',
                    'interpretation': 'Сценарий честного отказа на постороннем запросе понятен, когда целевой раздел присутствует в ручном меню.',
                },
            ],
        },
        {
            'session_id': 'U2',
            'role': 'client',
            'profile': 'Клиент, отслеживающий рацион и доступные разделы личного кабинета',
            'is_simulated': True,
            'tasks': [
                {
                    'task_id': 'T1',
                    'goal': 'Найти раздел питания, проверить основание выдачи и подтвердить переход',
                    'query': 'питание',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'nutrition',
                        'record_id': 'Q102',
                    },
                    'simulated_duration_sec': 190,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': 'O2',
                    'observation': 'Выбрал карточку «Питание» (Q102, score 0.707107), затем спросил, означает ли бейдж «Допуск: verified», что раздел питания уже оплачен в тарифе и проверен специалистом.',
                    'interpretation': 'Внутренний статус допуска эталона корпуса (record_status=verified) смешивается с правами доступа в аккаунте и предметной проверкой раздела.',
                },
                {
                    'task_id': 'T2',
                    'goal': 'Обработать запрос к закрытому для клиента разделу «подопечные»',
                    'query': 'подопечные',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'progress',
                        'note': 'переход в доступный раздел клиента после ролевого отката',
                    },
                    'simulated_duration_sec': 130,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': 'O3',
                    'observation': 'На баннере «status = fallback (role_restricted_manual_menu)» остановился и уточнил, произошёл ли сбой сервера или раздел относится к другой роли.',
                    'interpretation': 'Технический код fallback (role_restricted_manual_menu) выглядит как аварийная ошибка вместо понятного объяснения ролевой границы.',
                },
            ],
        },
        {
            'session_id': 'U3',
            'role': 'trainer',
            'profile': 'Тренер с опытом зарубежных фитнес-платформ, привыкший к англоязычным терминам',
            'is_simulated': True,
            'tasks': [
                {
                    'task_id': 'T1',
                    'goal': 'Найти раздел оплаты по буквальному русскому запросу и подтвердить выбор',
                    'query': 'цена абонемента',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'subscription',
                        'record_id': 'Q184',
                    },
                    'simulated_duration_sec': 165,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': None,
                    'observation': 'Нашёл карточку subscription (Q184, exact_train_words) и подтвердил переход без помощи.',
                    'interpretation': 'При совпадении буквальных слов корпуса базовый путь поиска и подтверждения выполняется в пределах лимита.',
                },
                {
                    'task_id': 'T2',
                    'goal': 'Обработать отсутствие результата на англоязычном запросе «my subscription»',
                    'query': 'my subscription',
                    'retry_query': 'subscription',
                    'follow_up_feedback': None,
                    'simulated_duration_sec': 300,
                    'time_limit_sec': 300,
                    'completed': False,
                    'moderator_help': False,
                    'observation_id': 'O4',
                    'observation': 'После ответа no_match на «my subscription» повторил запрос «subscription» на английском языке; не обнаружив указания о русском языке, достиг лимита 300 с без завершения T2.',
                    'interpretation': 'Сообщение no_match не называет языковое ограничение (только русский язык) и не предлагает пример корректного запроса.',
                },
            ],
        },
        {
            'session_id': 'U4',
            'role': 'trainer',
            'profile': 'Персональный тренер, работающий со списком клиентов и расписанием занятий',
            'is_simulated': True,
            'tasks': [
                {
                    'task_id': 'T1',
                    'goal': 'Найти список подопечных под ролью trainer и объяснить выдачу',
                    'query': 'подопечные',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'clients',
                        'record_id': 'Q308',
                    },
                    'simulated_duration_sec': 120,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': 'O6',
                    'observation': 'Получил карточку clients (Q308, score 1.0, lexicon_normalized) и интерпретировал 1.0 как 100% гарантию точности, не заметив подстановку словаря «подопечные -> клиенты».',
                    'interpretation': 'Значение score=1.0 усиливает избыточное доверие к выдаче, а технический тег lexicon_normalized остаётся незамеченным без человекочитаемого пояснения.',
                },
                {
                    'task_id': 'T2',
                    'goal': 'Проверить реакцию на запрос закрытого для тренера раздела «питание»',
                    'query': 'питание',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'schedule',
                        'note': 'выбор расписания из ручного меню тренера',
                    },
                    'simulated_duration_sec': 155,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': None,
                    'observation': 'Увидел ролевой откат (role_restricted_manual_menu) и переключился на ручное меню тренера.',
                    'interpretation': 'Ролевой фильтр надёжно блокирует недоступный раздел, но формулировка сообщения требует явного указания причины ограничения.',
                },
                {
                    'task_id': 'T3',
                    'goal': 'Обнаружить ошибку ранжирования на «график тренировок» и отправить правку correct',
                    'query': 'график тренировок',
                    'follow_up_feedback': {
                        'action': 'correct',
                        'record_id': 'Q047',
                        'proposed_intent': 'schedule',
                        'note': 'ожидался раздел расписания тренировок',
                    },
                    'verify_repeat_query': 'график тренировок',
                    'simulated_duration_sec': 215,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': True,
                    'observation_id': 'O5',
                    'observation': 'В выдаче по «график тренировок» не оказалось schedule (1-е progress Q047); в панели ui.py не нашёл кнопку исправления, отправил correct через API-шаблон с помощью модератора, затем повторил запрос и удивился, что выдача не изменилась при review_status=pending_review.',
                    'interpretation': 'Отсутствие UI-кнопки correct/reject и неразъяснённый статус pending_review создают ложное ожидание мгновенного переобучения модели.',
                },
            ],
        },
        {
            'session_id': 'U5',
            'role': 'client',
            'profile': 'Клиент с мобильным вводом (быстрые формулировки с опечатками и переходом в настройки)',
            'is_simulated': True,
            'tasks': [
                {
                    'task_id': 'T1',
                    'goal': 'Найти раздел калорий по разговорной формулировке «мои калории»',
                    'query': 'мои калории',
                    'follow_up_feedback': {
                        'action': 'select',
                        'selected_intent': 'nutrition',
                        'record_id': 'Q101',
                    },
                    'simulated_duration_sec': 210,
                    'time_limit_sec': 300,
                    'completed': True,
                    'moderator_help': False,
                    'observation_id': 'O7',
                    'observation': 'Увидел 3 карточки (1-е schedule Q079, 2-е chat Q126, 3-е nutrition Q101), усомнился в порядке выдачи, но выбрал нужный раздел «Питание» с 3-й позиции.',
                    'interpretation': 'Выдача топ-3 кнопок компенсирует доминирование стоп-слова «мои», однако порядок карточек без пояснения совпавших слов снижает доверие.',
                },
                {
                    'task_id': 'T2',
                    'goal': 'Дойти до раздела настроек после опечатки «насртойки профиля»',
                    'query': 'насртойки профиля',
                    'follow_up_feedback': None,
                    'simulated_duration_sec': 240,
                    'time_limit_sec': 300,
                    'completed': False,
                    'moderator_help': False,
                    'observation_id': 'O8',
                    'observation': 'После no_match на опечатке открыл блок ручного меню в панели ui.py, но не нашёл в списке кнопку «Настройки» (settings отсутствует среди 5 кнопок MANUAL_SECTIONS.client); задание T2 в UI не завершено.',
                    'interpretation': 'Сообщение no_match не предупреждает о чувствительности к опечаткам, а неполный список MANUAL_SECTIONS (5/10 у client и 4/10 у trainer) ломает резервный путь перехода.',
                },
            ],
        },
    ]


def build_backlog_items():
    return [
        {
            'id': 'B1',
            'priority': 'P1',
            'linked_observations': ['O1', 'O6'],
            'linked_sessions': ['U1', 'U4'],
            'linked_risks': ['RK5'],
            'problem': 'Числовое поле score (0.707107 / 1.0) трактуется как вероятность правильного ответа.',
            'change': 'Скрыть сырой score с основной кнопки или заменить подпись на «Текстовое сходство по словарю (не вероятность)» и перенести число в технический спойлер.',
            'expected_effect': 'Участник объясняет, что карточка подобрана по совпадению слов, а не с вероятностью 71% или 100%.',
            'verification': 'Повторный пост-вопрос о значении совпадения в реальных сессиях (0 ложных трактовок как вероятности) и проверка разметки ui.py автотестом.',
        },
        {
            'id': 'B2',
            'priority': 'P1',
            'linked_observations': ['O2'],
            'linked_sessions': ['U2'],
            'linked_risks': ['RK1', 'RK9'],
            'problem': 'Внутренний статус допуска эталона «Допуск: verified» путают с оплаченным доступом или медицинской проверкой раздела.',
            'change': 'Убрать технический бейдж verified с пользовательской карточки либо заменить на «Проверенный шаблон навигации · переход только по клику; права и условия проверяет платформа».',
            'expected_effect': 'Участник различает учебную/навигационную подсказку и фактическое разрешение доступа или медицинскую рекомендацию.',
            'verification': 'Контрольный вопрос после T1 в реальных сессиях («что означает проверенный статус?») и проверка отсутствия сырого бейджа verified в ui.py.',
        },
        {
            'id': 'B3',
            'priority': 'P1',
            'linked_observations': ['O4', 'O8'],
            'linked_sessions': ['U3', 'U5'],
            'linked_risks': ['RK6'],
            'problem': 'При статусе no_match пользователь не видит ограничений по русскому языку и опечаткам и зацикливается на повторном вводе.',
            'change': 'Обновить текст no_match: явно указать «Поддерживается только русский язык без опечаток», показать 2 примера запросов («абонемент», «расписание») и подсветить переход в ручное меню.',
            'expected_effect': 'Участник самостоятельно переформулирует запрос на русский язык без опечаток или осознанно выбирает раздел в ручном меню в пределах лимита.',
            'verification': 'Автотест текста ответа no_match + повтор задания T2 на реальных сессиях (снижение лимитных срывов).',
        },
        {
            'id': 'B4',
            'priority': 'P1',
            'linked_observations': ['O8'],
            'linked_sessions': ['U5'],
            'linked_risks': ['RK6'],
            'problem': 'Резервный блок MANUAL_SECTIONS в lab13/ui.py содержит только 5 из 10 разделов для client и 4 из 10 для trainer (отсутствует settings и др.).',
            'change': 'Генерировать список кнопок ручного меню из полного перечня разрешённых разделов config.json для выбранной роли (10/10 для client и 10/10 для trainer).',
            'expected_effect': 'Любой разрешённый раздел достижим через резервный сценарий manual_menu даже при no_match, off_topic или fallback.',
            'verification': 'Автотест совпадения списка кнопок MANUAL_SECTIONS с destinations config.json по обеим ролям + проверка T2 с опечаткой на разделе settings.',
        },
        {
            'id': 'B5',
            'priority': 'P2',
            'linked_observations': ['O5'],
            'linked_sessions': ['U4'],
            'linked_risks': ['RK4', 'RK5'],
            'problem': 'В веб-панели нет кнопок reject/correct, а статус pending_review не объясняет, почему модель не изменилась сразу.',
            'change': 'Добавить действия «Не подошло» (reject) и «Предложить другой раздел» (correct) в ui.py с пояснением: «Правка отправлена куратору на проверку; текущая выдача обновится только после ревизии».',
            'expected_effect': 'Участник оформляет правку без подсказки модератора и понимает роль офлайн-проверки куратором.',
            'verification': 'Выполнение T3 в реальных сессиях без вмешательства модератора и верный ответ на пост-вопрос о pending_review.',
        },
        {
            'id': 'B6',
            'priority': 'P2',
            'linked_observations': ['O3', 'O7'],
            'linked_sessions': ['U2', 'U5'],
            'linked_risks': ['RK2', 'RK5', 'RK6'],
            'problem': 'Технические коды role_restricted_manual_menu и отсутствие пояснения совпавших слов снижают понятность выдачи.',
            'change': 'Перевести баннер ролевого отката на понятный язык («Раздел недоступен для выбранной роли») и показывать в карточке совпавшие слова (shared_words) и замену словаря в понятном виде.',
            'expected_effect': 'Участник отличает ролевое ограничение от сбоя сервера и понимает, почему показана каждая из 3 карточек.',
            'verification': 'Отсутствие вопросов «сломался ли сервер?» на T2 и корректное объяснение причины показа карточки в пост-интервью.',
        },
    ]


def run_lab15_pilot(output_dir=RESULTS_DIR, config_path=DEFAULT_CONFIG_PATH):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / 'pilot_feedback.json'
        module = AlphaNavigatorModule.from_config(
            config_path,
            feedback_log_path=log_path,
            simulate_failure=False,
        )
        data_sha_before = data_hash(module.data_path)
        ann_sha_before = file_sha16(module.annotations_path)
        lex_sha_before = file_sha16(module.lexicon_path)

        executed_sessions = []
        t1_completed = 0
        t1_total = 0
        t2_completed = 0
        t2_total = 0
        t3_completed = 0
        t3_total = 0
        help_events = 0

        for spec in build_pilot_sessions():
            role = spec['role']
            executed_tasks = []
            for task in spec['tasks']:
                resp = module.evaluate({'text': task['query'], 'role': role})
                task_record = {
                    'task_id': task['task_id'],
                    'goal': task['goal'],
                    'query': task['query'],
                    'simulated_duration_sec': task['simulated_duration_sec'],
                    'time_limit_sec': task['time_limit_sec'],
                    'completed': task['completed'],
                    'moderator_help': task['moderator_help'],
                    'observation_id': task['observation_id'],
                    'observation': task['observation'],
                    'interpretation': task['interpretation'],
                    'api_response': {
                        'status': resp['status'],
                        'mode': resp['mode'],
                        'fallback_mode': resp['fallback_mode'],
                        'fallback_action': resp['fallback_action'],
                        'message': resp['message'],
                        'applied_lexicon': resp['applied_lexicon'],
                        'suggestions': [
                            {
                                'intent': item['intent'],
                                'label': item['label'],
                                'target': item['target'],
                                'score': item['score'],
                                'matched_query_id': item['matched_query_id'],
                                'matched_text': item['matched_text'],
                                'record_status': item['record_status'],
                                'selection_basis': item['selection_basis'],
                                'shared_words': item['shared_words'],
                            }
                            for item in resp['suggestions']
                        ],
                    },
                }

                if task.get('retry_query'):
                    retry_resp = module.evaluate({'text': task['retry_query'], 'role': role})
                    task_record['retry_response'] = {
                        'query': task['retry_query'],
                        'status': retry_resp['status'],
                        'suggestions_count': len(retry_resp['suggestions']),
                        'message': retry_resp['message'],
                    }

                if task.get('follow_up_feedback'):
                    fb_payload = dict(task['follow_up_feedback'])
                    fb_payload['request_id'] = resp['request_id']
                    fb_payload['actor_role'] = role
                    fb_resp = module.record_feedback(fb_payload)
                    task_record['feedback_response'] = {
                        'event_id': fb_resp['event_id'],
                        'status': fb_resp['status'],
                        'review_status': fb_resp['review_status'],
                        'ui_next_step': fb_resp['ui_next_step'],
                        'model_updated': fb_resp['model_updated'],
                        'dataset_modified': fb_resp['dataset_modified'],
                    }

                if task.get('verify_repeat_query'):
                    repeat_resp = module.evaluate({'text': task['verify_repeat_query'], 'role': role})
                    task_record['repeat_after_correct'] = {
                        'query': task['verify_repeat_query'],
                        'status': repeat_resp['status'],
                        'top_intent': repeat_resp['suggestions'][0]['intent'] if repeat_resp['suggestions'] else None,
                        'all_intents': [item['intent'] for item in repeat_resp['suggestions']],
                    }

                if task['task_id'] == 'T1':
                    t1_total += 1
                    if task['completed']:
                        t1_completed += 1
                elif task['task_id'] == 'T2':
                    t2_total += 1
                    if task['completed']:
                        t2_completed += 1
                elif task['task_id'] == 'T3':
                    t3_total += 1
                    if task['completed']:
                        t3_completed += 1
                if task['moderator_help']:
                    help_events += 1

                executed_tasks.append(task_record)

            executed_sessions.append({
                'session_id': spec['session_id'],
                'role': role,
                'profile': spec['profile'],
                'is_simulated': spec['is_simulated'],
                'tasks': executed_tasks,
            })

        data_sha_after = data_hash(module.data_path)
        ann_sha_after = file_sha16(module.annotations_path)
        lex_sha_after = file_sha16(module.lexicon_path)
        feedback_summary = module.feedback_summary()

    ui_gaps = inspect_ui_gaps(config_path=config_path)
    backlog = build_backlog_items()
    health_snapshot = module.health()

    walkthrough_doc = {
        'lab': 'lab15',
        'method': 'cognitive_walkthrough_pilot_simulation',
        'substitute_method_agreed_with_instructor': True,
        'is_simulated_pilot': True,
        'real_users_tested': False,
        'caveat': (
            'По согласованию с преподавателем в рамках учебной итерации ЛР 15 применён заменяющий метод - '
            'когнитивный пилот-прогон 5 профилей (U1-U5) до проведения реальных пользовательских сессий. '
            'HTTP/API-ответы получены на реальной сборке AlphaNavigatorModule 0.1.0-alpha, а длительности и '
            'реакции участников симулированы для отработки протокола и аудита карточек. Данные нельзя '
            'объединять с реальными сессиями или использовать как доказательство продуктового эффекта.'
        ),
        'python_version': platform.python_version(),
        'alpha_version': health_snapshot['alpha_version'],
        'model': health_snapshot['model'],
        'model_version': health_snapshot['model_version'],
        'config_hash': health_snapshot['config_hash'],
        'data_version': DATA_VERSION,
        'lexicon_version': health_snapshot['lexicon_version'],
        'integrity_checks': {
            'data_sha16_before': data_sha_before,
            'data_sha16_after': data_sha_after,
            'data_unchanged': data_sha_before == data_sha_after == DATA_VERSION,
            'annotations_sha16_before': ann_sha_before,
            'annotations_sha16_after': ann_sha_after,
            'annotations_unchanged': ann_sha_before == ann_sha_after,
            'lexicon_sha16_before': lex_sha_before,
            'lexicon_sha16_after': lex_sha_after,
            'lexicon_unchanged': lex_sha_before == lex_sha_after,
        },
        'ui_gap_audit': ui_gaps,
        'sessions_count': len(executed_sessions),
        'roles_distribution': {
            'client': sum(1 for item in executed_sessions if item['role'] == 'client'),
            'trainer': sum(1 for item in executed_sessions if item['role'] == 'trainer'),
        },
        'pilot_feedback_summary': {
            'total_events': feedback_summary['total_events'],
            'recorded': feedback_summary['recorded'],
            'pending_review': feedback_summary['pending_review'],
        },
        'sessions': executed_sessions,
    }

    walkthrough_path = out_dir / 'pilot_walkthrough.json'
    walkthrough_path.write_text(json.dumps(walkthrough_doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    walkthrough_sha16 = file_sha16(walkthrough_path)

    summary_doc = {
        'lab': 'lab15',
        'is_simulated_pilot': True,
        'real_users_tested': False,
        'alpha_version': health_snapshot['alpha_version'],
        'config_hash': health_snapshot['config_hash'],
        'data_version': DATA_VERSION,
        'lexicon_sha16': lex_sha_before,
        'pilot_walkthrough_sha16': walkthrough_sha16,
        'sessions_count': len(executed_sessions),
        'task_outcomes': {
            'T1_completed': t1_completed,
            'T1_total': t1_total,
            'T2_completed': t2_completed,
            'T2_total': t2_total,
            'T3_completed': t3_completed,
            'T3_total': t3_total,
            'moderator_help_events': help_events,
        },
        'ui_gap_audit': ui_gaps,
        'backlog_counts': {
            'total': len(backlog),
            'P1': sum(1 for item in backlog if item['priority'] == 'P1'),
            'P2': sum(1 for item in backlog if item['priority'] == 'P2'),
        },
        'backlog': backlog,
        'new_risk_added': 'RK9',
        'updated_risks': ['RK5', 'RK6'],
        'real_sessions_planned': 5,
    }

    summary_path = out_dir / 'lab15_summary.json'
    summary_path.write_text(json.dumps(summary_doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    summary_sha16 = file_sha16(summary_path)

    return {
        'walkthrough_path': str(walkthrough_path),
        'walkthrough_sha16': walkthrough_sha16,
        'summary_path': str(summary_path),
        'summary_sha16': summary_sha16,
        'walkthrough_doc': walkthrough_doc,
        'summary_doc': summary_doc,
    }
