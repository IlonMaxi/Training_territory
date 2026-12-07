import json
from pathlib import Path
import tempfile
import unittest

from ..data import DATA_VERSION, data_hash
from ..lab13.module import AlphaNavigatorModule, ContractError, DEFAULT_CONFIG_PATH, load_config
from .audit import LAB_DIR, file_sha16, run_lab14_audit


class Lab14AuditAndRiskGuardsTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_path = Path(self.tmp_dir.name) / 'feedback.json'
        self.normal = AlphaNavigatorModule.from_config(
            DEFAULT_CONFIG_PATH,
            feedback_log_path=self.log_path,
            simulate_failure=False,
        )
        self.degraded = AlphaNavigatorModule.from_config(
            DEFAULT_CONFIG_PATH,
            feedback_log_path=self.log_path,
            simulate_failure=True,
        )

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_observed_failure_examples_reproducible(self):
        with tempfile.TemporaryDirectory() as out_tmp:
            res = run_lab14_audit(output_dir=out_tmp)
            doc = res['limitation_doc']
            summary = res['summary_doc']

            self.assertEqual(doc['observed_cases_count'], 7)
            self.assertTrue(doc['integrity_checks']['data_unchanged'])
            self.assertTrue(doc['integrity_checks']['annotations_unchanged'])
            self.assertTrue(doc['integrity_checks']['lexicon_unchanged'])

            by_id = {case['case_id']: case['observed'] for case in doc['cases']}

            self.assertEqual(by_id['F1_foreign_language']['status'], 'no_match')
            self.assertEqual(by_id['F1_foreign_language']['all_suggestion_intents'], [])

            self.assertEqual(by_id['F2_typo_transposition']['status'], 'no_match')
            self.assertEqual(by_id['F2_typo_transposition']['all_suggestion_intents'], [])

            self.assertEqual(by_id['F3_fallback_synonym_lost']['status'], 'fallback')
            self.assertEqual(by_id['F3_fallback_synonym_lost']['fallback_mode'], 'manual_menu_only')
            self.assertEqual(by_id['F3_fallback_synonym_lost']['all_suggestion_intents'], [])

            self.assertEqual(by_id['F4_negation_ignored']['status'], 'ok')
            self.assertEqual(by_id['F4_negation_ignored']['top_suggestion']['intent'], 'subscription')

            self.assertEqual(by_id['F5_polysemy_lexicon_false_positive']['status'], 'ok')
            self.assertEqual(by_id['F5_polysemy_lexicon_false_positive']['top_suggestion']['intent'], 'nutrition')
            self.assertEqual(by_id['F5_polysemy_lexicon_false_positive']['top_suggestion']['selection_basis'], 'lexicon_normalized')

            self.assertEqual(by_id['F6_known_words_confusion']['status'], 'ok')
            self.assertEqual(by_id['F6_known_words_confusion']['top_suggestion']['intent'], 'progress')
            self.assertNotIn('schedule', by_id['F6_known_words_confusion']['all_suggestion_intents'])

            self.assertEqual(by_id['F7_stopword_dominance']['status'], 'ok')
            self.assertEqual(by_id['F7_stopword_dominance']['top_suggestion']['intent'], 'schedule')
            self.assertEqual(by_id['F7_stopword_dominance']['all_suggestion_intents'][2], 'nutrition')

            diag = summary['alpha_validation_diagnostic']
            self.assertEqual(diag['n_queries'], 63)
            self.assertFalse(diag['is_blind_evaluation'])
            self.assertTrue(diag['test_split_untouched'])
            self.assertLessEqual(diag['other_wrong'], 2)
            self.assertFalse(diag['passes_lab08_auto_nav_thresholds'])

    def test_high_risk_rk1_unverified_record_blocked(self):
        self.normal.set_record_status('Q184', 'unknown')
        resp = self.normal.evaluate({'text': 'абонемент', 'role': 'client'})
        ids = [item['matched_query_id'] for item in resp['suggestions']]
        self.assertNotIn('Q184', ids)
        for item in resp['suggestions']:
            self.assertEqual(item['record_status'], 'verified')

    def test_high_risk_rk2_role_and_localhost_guards(self):
        cfg = load_config(DEFAULT_CONFIG_PATH)
        self.assertEqual(cfg['host'], '127.0.0.1')
        self.assertTrue(cfg['human_decision_required'])

        resp = self.normal.evaluate({'text': 'подопечные', 'role': 'client'})
        self.assertEqual(resp['status'], 'fallback')
        self.assertEqual(resp['suggestions'], [])

        with self.assertRaises(ContractError) as forbidden_ctx:
            self.normal.record_feedback({
                'record_id': 'Q308',
                'action': 'select',
                'actor_role': 'client',
                'selected_intent': 'clients',
            })
        self.assertEqual(forbidden_ctx.exception.http_status, 403)
        self.assertEqual(forbidden_ctx.exception.code, 'role_forbidden')

        with self.assertRaises(ContractError) as curator_ctx:
            self.normal.record_feedback({
                'record_id': 'Q184',
                'action': 'escalate',
                'actor_role': 'curator',
            })
        self.assertEqual(curator_ctx.exception.http_status, 400)
        self.assertEqual(curator_ctx.exception.code, 'invalid_actor_role')

    def test_high_risk_rk3_no_pii_and_unknown_fields_rejected(self):
        with self.assertRaises(ContractError) as intent_ctx:
            self.normal.evaluate({'text': 'абонемент', 'role': 'client', 'email': 'client@example.com'})
        self.assertEqual(intent_ctx.exception.code, 'unknown_fields')

        with self.assertRaises(ContractError) as fb_ctx:
            self.normal.record_feedback({
                'action': 'reject',
                'actor_role': 'client',
                'phone': '+79990000000',
            })
        self.assertEqual(fb_ctx.exception.code, 'unknown_fields')

    def test_high_risk_rk4_feedback_cannot_poison_or_overflow(self):
        data_sha_before = data_hash(self.normal.data_path)
        lex_sha_before = file_sha16(self.normal.lexicon_path)

        fb = self.normal.record_feedback({
            'record_id': 'Q012',
            'action': 'correct',
            'actor_role': 'client',
            'proposed_intent': 'nutrition',
            'note': 'перенести борщ в питание',
        })
        self.assertEqual(fb['review_status'], 'pending_review')
        self.assertFalse(fb['model_updated'])
        self.assertFalse(fb['dataset_modified'])

        after = self.normal.evaluate({'text': 'как приготовить борщ', 'role': 'client'})
        self.assertEqual(after['status'], 'off_topic')
        self.assertEqual(data_hash(self.normal.data_path), DATA_VERSION)
        self.assertEqual(data_hash(self.normal.data_path), data_sha_before)
        self.assertEqual(file_sha16(self.normal.lexicon_path), lex_sha_before)

        with self.assertRaises(ContractError) as long_ctx:
            self.normal.evaluate({'text': 'а' * 501, 'role': 'client'})
        self.assertEqual(long_ctx.exception.code, 'query_too_long')

        oversized = json.dumps({'text': 'a' * 4100, 'role': 'client'}).encode('utf-8')
        with self.assertRaises(ContractError) as body_ctx:
            self.normal.parse_raw_body(oversized)
        self.assertEqual(body_ctx.exception.code, 'payload_too_large')

    def test_required_lab14_markdown_artifacts_exist_and_reference_versions(self):
        required = ('model_card.md', 'risk_register.md', 'failure_examples.md', 'mitigations.md', 'README.md')
        for name in required:
            path = LAB_DIR / name
            self.assertTrue(path.exists(), msg=f'Отсутствует обязательный файл {name}')
            self.assertGreater(path.stat().st_size, 300, msg=f'Файл {name} слишком короткий')

        mc = (LAB_DIR / 'model_card.md').read_text(encoding='utf-8')
        for marker in ('0.1.0-alpha', '60d80a7acb7eb7fa', '95b82eee46b7e7eb', 'Прямо запрещено'):
            self.assertIn(marker, mc)

        rr = (LAB_DIR / 'risk_register.md').read_text(encoding='utf-8')
        for marker in ('RK1', 'RK2', 'RK3', 'RK4', 'RK5', 'RK6', 'RK7', 'RK8', 'Приватность', 'Fairness'):
            self.assertIn(marker, rr)

        fe = (LAB_DIR / 'failure_examples.md').read_text(encoding='utf-8')
        for marker in ('my subscription', 'насртойки профиля', 'не абонемент', 'блок питания', 'Ожидаемые риски'):
            self.assertIn(marker, fe)

        mit = (LAB_DIR / 'mitigations.md').read_text(encoding='utf-8')
        for marker in ('RK1', 'RK4', 'Открытые риски', 'Остановить сервис'):
            self.assertIn(marker, mit)


if __name__ == '__main__':
    unittest.main()
