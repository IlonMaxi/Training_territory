import hashlib
import json
from pathlib import Path
import platform
import tempfile

from ..data import DATA_VERSION, data_hash, load_clean, select
from ..lab13.module import AlphaNavigatorModule, DEFAULT_CONFIG_PATH
from ..metrics import accuracy, macro_f1, per_class, wrong_navigation_rate

LAB_DIR = Path(__file__).resolve().parent
RESULTS_DIR = LAB_DIR.parent / 'results' / 'lab14'
LIMITATION_EXAMPLES_PATH = RESULTS_DIR / 'limitation_examples.json'
AUDIT_SUMMARY_PATH = RESULTS_DIR / 'audit_summary.json'


def file_sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def build_failure_cases():
    return [
        {
            'case_id': 'F1_foreign_language',
            'segment': 'Другой язык (латиница)',
            'query': 'my subscription',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'subscription',
            'command': 'python -m navigator_lab.lab13 query --text "my subscription" --role client',
            'source_protocol': 'navigator_lab/results/lab13/walkthrough.json (step intent_no_match_en)',
            'why_it_fails': 'Обучающий словарь train (258 слов) и словарь lexicon_v1.json (19 правил) содержат только русскоязычные термины, поэтому запрос даёт пустой вектор и статус no_match.',
        },
        {
            'case_id': 'F2_typo_transposition',
            'segment': 'Опечатка (перестановка букв, требование R1)',
            'query': 'насртойки профиля',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'settings',
            'command': 'python -m navigator_lab.lab13 query --text "насртойки профиля" --role client',
            'source_protocol': 'Спецтест опечаток ЛР 8-9 (Q154) и прямой прогон AlphaNavigatorModule',
            'why_it_fails': 'Словесный TF-IDF сравнивает только точные слова; слова «насртойки» и формы «профиля» нет ни в train, ни в lexicon_v1.json, поэтому возвращается no_match.',
        },
        {
            'case_id': 'F3_fallback_synonym_lost',
            'segment': 'Отказ улучшенного компонента (--simulate-failure)',
            'query': 'абонемент',
            'role': 'client',
            'simulate_failure': True,
            'expected_intent': 'subscription',
            'command': 'python -m navigator_lab.lab13 query --text "абонемент" --role client --simulate-failure',
            'source_protocol': 'navigator_lab/results/lab13/walkthrough.json (step intent_fallback_synonym_lost)',
            'why_it_fails': 'При отключении словаря lexicon_v1.json форма «абонемент» теряет соответствие с «абонемента» из train; модуль честно переходит в fallback (manual_menu_only) с пустой выдачей.',
        },
        {
            'case_id': 'F4_negation_ignored',
            'segment': 'Отрицание в запросе (мешок слов)',
            'query': 'не абонемент',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'not_subscription',
            'command': 'python -m navigator_lab.lab13 query --text "не абонемент" --role client',
            'source_protocol': 'Отдельный проверочный запрос ЛР 14 (limitation_examples.json)',
            'why_it_fails': 'Токенизатор и TF-IDF не учитывают синтаксическое отрицание; частица «не» не отменяет вес термина «абонемент» -> «абонемента», поэтому отвергаемый раздел subscription оказывается первым.',
        },
        {
            'case_id': 'F5_polysemy_lexicon_false_positive',
            'segment': 'Многозначное слово и контекстная ошибка словаря K2',
            'query': 'блок питания',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'other',
            'command': 'python -m navigator_lab.lab13 query --text "блок питания" --role client',
            'source_protocol': 'Отдельный проверочный запрос ЛР 14 (limitation_examples.json)',
            'why_it_fails': 'Слово «блок» отсутствует в словаре train, а правило lexicon_v1.json безусловно заменяет «питания» на «рациона» без учёта контекста, из-за чего посторонний запрос ошибочно ведёт в nutrition.',
        },
        {
            'case_id': 'F6_known_words_confusion',
            'segment': 'Путаница разделов при всех известных словах',
            'query': 'график тренировок',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'schedule',
            'command': 'python -m navigator_lab.lab13 query --text "график тренировок" --role client',
            'source_protocol': 'Validation Q075 (ЛР 8-9) и прямой прогон AlphaNavigatorModule',
            'why_it_fails': 'Модель без биграмм и контекста привязывается к редкому слову «график» из эталона Q047 («график веса», progress) с более высоким IDF, и целевой раздел schedule не попадает даже в топ-3.',
        },
        {
            'case_id': 'F7_stopword_dominance',
            'segment': 'Доминирование служебного слова над термином раздела',
            'query': 'мои калории',
            'role': 'client',
            'simulate_failure': False,
            'expected_intent': 'nutrition',
            'command': 'python -m navigator_lab.lab13 query --text "мои калории" --role client',
            'source_protocol': 'Таксономия ошибок ЛР 8 и прямой прогон AlphaNavigatorModule',
            'why_it_fails': 'Даже после замены «калории» -> «калорий» служебное слово «мои» даёт более высокое косинусное сходство с эталонами schedule (Q079) и chat (Q126), смещая целевой раздел nutrition на 3-е место.',
        },
    ]


def compute_validation_diagnostic(config_path=DEFAULT_CONFIG_PATH):
    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / 'feedback.json'
        module = AlphaNavigatorModule.from_config(config_path, feedback_log_path=log_path, simulate_failure=False)
    rows = load_clean()
    val = select(rows, 'validation')
    labels = sorted({row['label'] for row in rows})
    y_true = [row['label'] for row in val]
    y_pred = []
    top3_hits = 0
    nav_total = 0
    other_wrong = 0
    other_total = 0
    no_answer = 0
    lexicon_triggered = 0

    for row in val:
        tokens, applied, _, _ = module.normalize_with_lexicon(row['text'])
        if applied:
            lexicon_triggered += 1
        ranking = module.rank_tokens(tokens)
        pred = ranking[0]['label'] if ranking else None
        y_pred.append(pred)
        if pred is None:
            no_answer += 1
        if row['label'] == 'other':
            other_total += 1
            if pred is not None and pred != 'other':
                other_wrong += 1
        else:
            nav_total += 1
            top3 = []
            for item in ranking:
                if item['label'] != 'other' and item['label'] not in top3:
                    top3.append(item['label'])
                if len(top3) == 3:
                    break
            if row['label'] in top3:
                top3_hits += 1

    per_cls = per_class(y_true, y_pred, labels)
    zero_recall = [row['label'] for row in per_cls if row['recall'] == 0.0]
    wnr = wrong_navigation_rate(y_true, y_pred, no_action=(None, 'other'))
    correct = sum(t == p for t, p in zip(y_true, y_pred))

    return {
        'split': 'validation',
        'n_queries': len(val),
        'is_blind_evaluation': False,
        'caveat': (
            'lexicon_v1.json составлен после анализа таксономии ошибок validation в ЛР 8; '
            'метрики ниже служат диагностическим контролем (включая проверку защитного лимита other <= 2/8), '
            'а не слепой оценкой обобщения. Отложенный test (58 фраз) не использовался.'
        ),
        'macro_f1': round(macro_f1(y_true, y_pred, labels), 3),
        'accuracy': round(accuracy(y_true, y_pred), 3),
        'correct': correct,
        'no_answer': no_answer,
        'wrong_navigations': round(wnr * len(val)),
        'wrong_navigation_rate': round(wnr, 3),
        'other_wrong': other_wrong,
        'other_total': other_total,
        'top3_hits': top3_hits,
        'top3_total': nav_total,
        'top3_rate': round(top3_hits / nav_total, 3),
        'lexicon_triggered_queries': lexicon_triggered,
        'zero_recall_classes': zero_recall,
        'passes_lab08_auto_nav_thresholds': False,
        'test_split_untouched': True,
    }


def run_lab14_audit(output_dir=RESULTS_DIR, config_path=DEFAULT_CONFIG_PATH):
    out_path = Path(output_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / 'feedback.json'
        normal = AlphaNavigatorModule.from_config(config_path, feedback_log_path=log_path, simulate_failure=False)
        degraded = AlphaNavigatorModule.from_config(config_path, feedback_log_path=log_path, simulate_failure=True)

        data_sha_before = data_hash(normal.data_path)
        annotations_sha_before = data_hash(normal.annotations_path)
        lexicon_sha_before = file_sha16(normal.lexicon_path)

        examples_output = []
        for spec in build_failure_cases():
            target_mod = degraded if spec['simulate_failure'] else normal
            response = target_mod.evaluate({'text': spec['query'], 'role': spec['role']})
            top = response['suggestions'][0] if response['suggestions'] else None
            examples_output.append({
                'case_id': spec['case_id'],
                'segment': spec['segment'],
                'input': {
                    'text': spec['query'],
                    'role': spec['role'],
                    'simulate_failure': spec['simulate_failure'],
                },
                'expected_intent': spec['expected_intent'],
                'command': spec['command'],
                'source_protocol': spec['source_protocol'],
                'why_it_fails': spec['why_it_fails'],
                'observed': {
                    'status': response['status'],
                    'mode': response['mode'],
                    'fallback_mode': response['fallback_mode'],
                    'applied_lexicon': response['applied_lexicon'],
                    'top_suggestion': (
                        {
                            'intent': top['intent'],
                            'matched_query_id': top['matched_query_id'],
                            'matched_text': top['matched_text'],
                            'score': top['score'],
                            'selection_basis': top['selection_basis'],
                            'record_status': top['record_status'],
                        }
                        if top is not None
                        else None
                    ),
                    'all_suggestion_intents': [s['intent'] for s in response['suggestions']],
                    'fallback_action': response['fallback_action'],
                },
                'full_response': response,
            })

        data_sha_after = data_hash(normal.data_path)
        annotations_sha_after = data_hash(normal.annotations_path)
        lexicon_sha_after = file_sha16(normal.lexicon_path)
        health = normal.health()

    diagnostic = compute_validation_diagnostic(config_path=config_path)

    limitation_doc = {
        'metadata': {
            'lab': 'lab14',
            'system': 'Training Territory AI Navigator Alpha',
            'alpha_version': health['alpha_version'],
            'model': health['model'],
            'model_version': health['model_version'],
            'config_id': health['config_id'],
            'config_hash': health['config_hash'],
            'data_version': health['data_version'],
            'annotations_version': annotations_sha_before,
            'lexicon_version': health['lexicon_version'],
            'lexicon_file_sha256_16': lexicon_sha_before,
            'index_scope': health['index_scope'],
            'environment': {
                'python': platform.python_version(),
                'implementation': platform.python_implementation(),
                'system': platform.system(),
                'command': 'python -m navigator_lab.lab14 run',
            },
        },
        'integrity_checks': {
            'data_unchanged': data_sha_before == data_sha_after == DATA_VERSION,
            'annotations_unchanged': annotations_sha_before == annotations_sha_after,
            'lexicon_unchanged': lexicon_sha_before == lexicon_sha_after,
        },
        'observed_cases_count': len(examples_output),
        'cases': examples_output,
    }

    summary_doc = {
        'metadata': limitation_doc['metadata'],
        'integrity_checks': limitation_doc['integrity_checks'],
        'baseline_validation_reference': {
            'source': 'ЛР 7 - ЛР 9 (слепая оценка словесного TF-IDF на validation, 63 фразы)',
            'macro_f1': 0.425,
            'macro_f1_bootstrap_ci95': [0.319, 0.504],
            'accuracy': 0.460,
            'correct': 29,
            'total': 63,
            'wrong_navigations': 23,
            'no_answer': 8,
            'other_wrong': 2,
            'other_total': 8,
            'top3_hits': 39,
            'top3_total': 55,
            'zero_recall_classes': ['clients', 'support', 'trainer'],
            'latency_p95_ms': 0.330,
        },
        'rejected_e01_reference': {
            'source': 'ЛР 9 (отклонённый кандидат char_wb 3-5 на validation, 63 фразы)',
            'macro_f1': 0.469,
            'accuracy': 0.508,
            'wrong_navigations': 27,
            'other_wrong': 6,
            'other_total': 8,
            'top3_hits': 46,
            'top3_total': 55,
            'decision': 'rejected',
        },
        'alpha_validation_diagnostic': diagnostic,
        'observed_failure_case_ids': [c['case_id'] for c in examples_output],
    }

    lim_file = out_path / 'limitation_examples.json'
    sum_file = out_path / 'audit_summary.json'
    lim_file.write_text(json.dumps(limitation_doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    sum_file.write_text(json.dumps(summary_doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    return {
        'limitation_examples_path': str(lim_file),
        'audit_summary_path': str(sum_file),
        'limitation_examples_sha16': file_sha16(lim_file),
        'audit_summary_sha16': file_sha16(sum_file),
        'limitation_doc': limitation_doc,
        'summary_doc': summary_doc,
    }
