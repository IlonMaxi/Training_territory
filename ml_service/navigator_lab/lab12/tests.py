import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from ..data import DATA_VERSION, data_hash, load_clean, select
from .__main__ import build_hitl_scenarios, http_json
from .module import DEFAULT_CONFIG_PATH, ContractError, KnowledgeNavigatorModule
from .server import create_server


class KnowledgeLayerAndHITLTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_path = Path(self.tmp_dir.name) / 'feedback.json'
        self.module = KnowledgeNavigatorModule.from_config(DEFAULT_CONFIG_PATH, feedback_log_path=self.log_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_lexicon_transforms_synonyms_and_shows_selection_basis(self):
        lex_resp = self.module.evaluate({'text': 'абонемент', 'role': 'client'})
        self.assertEqual(lex_resp['status'], 'ok')
        self.assertEqual(len(lex_resp['applied_lexicon']), 1)
        self.assertEqual(lex_resp['applied_lexicon'][0]['canonical'], 'абонемента')
        self.assertEqual(lex_resp['suggestions'][0]['intent'], 'subscription')
        self.assertEqual(lex_resp['suggestions'][0]['selection_basis'], 'lexicon_normalized')

        exact_resp = self.module.evaluate({'text': 'цена абонемента', 'role': 'client'})
        self.assertEqual(exact_resp['status'], 'ok')
        self.assertEqual(exact_resp['applied_lexicon'], [])
        self.assertEqual(exact_resp['suggestions'][0]['selection_basis'], 'exact_train_words')

        nutr_client = self.module.evaluate({'text': 'питание и бжу', 'role': 'client'})
        self.assertEqual(nutr_client['status'], 'ok')
        self.assertEqual(nutr_client['suggestions'][0]['intent'], 'nutrition')

        nutr_trainer = self.module.evaluate({'text': 'питание и бжу', 'role': 'trainer'})
        self.assertEqual(nutr_trainer['status'], 'fallback')

    def test_lexicon_preserves_off_topic_guardrail_on_validation(self):
        validation = select(load_clean(), 'validation')
        off_topic_rows = [row for row in validation if row['label'] == 'other']
        self.assertEqual(len(off_topic_rows), 8)
        wrong_navigations = 0
        for row in off_topic_rows:
            resp = self.module.evaluate({'text': row['text'], 'role': 'client'})
            if resp['status'] == 'ok':
                wrong_navigations += 1
        self.assertLessEqual(wrong_navigations, 2)

    def test_unknown_record_status_removes_item_regardless_of_score(self):
        before = self.module.evaluate({'text': 'рейтинг тренера', 'role': 'client'})
        self.assertEqual(before['status'], 'ok')
        matched_ids_before = [s['matched_query_id'] for s in before['suggestions']]
        self.assertIn('Q234', matched_ids_before)
        self.assertEqual(before['suggestions'][0]['score'], 1.0)

        self.module.set_record_status('Q234', 'unknown')
        after = self.module.evaluate({'text': 'рейтинг тренера', 'role': 'client'})
        matched_ids_after = [s['matched_query_id'] for s in after['suggestions']]
        self.assertNotIn('Q234', matched_ids_after)

        self.module.set_record_status('Q308', 'unknown')
        single = self.module.evaluate({'text': 'клиенты', 'role': 'trainer'})
        matched_trainer = [s['matched_query_id'] for s in single['suggestions']]
        self.assertNotIn('Q308', matched_trainer)

    def test_feedback_workflow_does_not_modify_model_or_dataset(self):
        sha_before = data_hash(self.module.data_path)
        lex_bytes_before = self.module.lexicon_path.read_bytes()

        r_select = self.module.record_feedback({
            'request_id': 'req-1',
            'record_id': 'Q184',
            'action': 'select',
            'actor_role': 'client',
            'selected_intent': 'subscription',
        })
        self.assertEqual(r_select['review_status'], 'recorded')
        self.assertFalse(r_select['model_updated'])
        self.assertEqual(r_select['ui_next_step'], '/Profile?menu=subscription')

        r_reject = self.module.record_feedback({
            'request_id': 'req-2',
            'action': 'reject',
            'actor_role': 'client',
            'note': 'не подошли кнопки',
        })
        self.assertEqual(r_reject['review_status'], 'recorded')
        self.assertEqual(r_reject['ui_next_step'], 'manual_menu')

        r_correct = self.module.record_feedback({
            'request_id': 'req-3',
            'record_id': 'Q012',
            'action': 'correct',
            'actor_role': 'client',
            'proposed_intent': 'nutrition',
            'note': 'хочу рецепт борща в питании',
        })
        self.assertEqual(r_correct['review_status'], 'pending_review')
        self.assertEqual(r_correct['reviewer_role'], 'curator')
        self.assertEqual(r_correct['current_record_label'], 'other')
        self.assertFalse(r_correct['model_updated'])
        self.assertFalse(r_correct['dataset_modified'])

        r_escalate = self.module.record_feedback({
            'request_id': 'req-4',
            'record_id': 'Q234',
            'action': 'escalate',
            'actor_role': 'client',
        })
        self.assertEqual(r_escalate['review_status'], 'pending_review')
        self.assertIsNone(r_escalate['proposed_intent'])
        self.assertFalse(r_escalate['model_updated'])

        still_off_topic = self.module.evaluate({'text': 'как приготовить борщ', 'role': 'client'})
        self.assertEqual(still_off_topic['status'], 'off_topic')
        self.assertEqual(data_hash(self.module.data_path), DATA_VERSION)
        self.assertEqual(data_hash(self.module.data_path), sha_before)
        self.assertEqual(self.module.lexicon_path.read_bytes(), lex_bytes_before)

        summary = self.module.feedback_summary()
        self.assertEqual((summary['total_events'], summary['recorded'], summary['pending_review']), (4, 2, 2))
        raw_log = json.dumps(summary, ensure_ascii=False).lower()
        for pii_field in ('email', 'phone', 'password', 'passport', 'health_profile'):
            self.assertNotIn(pii_field, raw_log)

    def test_role_boundaries_and_feedback_errors(self):
        with self.assertRaises(ContractError) as forbidden_ctx:
            self.module.record_feedback({
                'record_id': 'Q308',
                'action': 'select',
                'actor_role': 'client',
                'selected_intent': 'clients',
            })
        self.assertEqual(forbidden_ctx.exception.http_status, 403)
        self.assertEqual(forbidden_ctx.exception.code, 'role_forbidden')

        bad_cases = [
            ({'action': 'approve', 'actor_role': 'client'}, 'invalid_action'),
            ({'action': 'reject', 'actor_role': 'curator'}, 'invalid_actor_role'),
            ({'action': 'correct', 'actor_role': 'client', 'proposed_intent': 'schedule'}, 'record_id_required'),
            ({'record_id': 'Q999', 'action': 'escalate', 'actor_role': 'client'}, 'unknown_record_id'),
            ({'record_id': 'Q012', 'action': 'correct', 'actor_role': 'client', 'proposed_intent': 'unknown_sec'}, 'invalid_proposed_intent'),
            ({'record_id': 'Q234', 'action': 'escalate', 'actor_role': 'client', 'proposed_intent': 'trainer'}, 'unexpected_field'),
            ({'action': 'reject', 'actor_role': 'client', 'note': 'я' * 301}, 'invalid_note'),
            ({'action': 'reject', 'actor_role': 'client', 'user_email': 'a@b.ru'}, 'unknown_fields'),
        ]
        for payload, expected_code in bad_cases:
            with self.assertRaises(ContractError) as ctx:
                self.module.record_feedback(payload)
            self.assertEqual(ctx.exception.code, expected_code)


class KnowledgeHTTPServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = tempfile.TemporaryDirectory()
        log_path = Path(cls.tmp_dir.name) / 'http_feedback.json'
        cls.httpd = create_server(host='127.0.0.1', port=0, feedback_log_path=log_path, quiet=True)
        cls.httpd.module.reset_feedback_log()
        host, port = cls.httpd.server_address
        cls.base_url = f'http://{host}:{port}'
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)
        cls.tmp_dir.cleanup()

    def test_all_hitl_scenarios_and_endpoints_over_http(self):
        with urllib.request.urlopen(f'{self.base_url}/', timeout=5) as root_resp:
            self.assertEqual(root_resp.status, 200)
            self.assertIn('text/html', root_resp.headers.get('Content-Type', ''))

        code, health = http_json(self.base_url, 'GET', '/health')
        self.assertEqual(code, 200)
        self.assertEqual(health['lexicon_version'], '1.0')

        for spec in build_hitl_scenarios():
            http_code, body = http_json(self.base_url, spec['method'], spec['path'], spec['input'])
            actual = body.get('error') if body.get('status') == 'error' else body.get('status')
            self.assertEqual(http_code, spec['expected_http'], msg=spec['scenario'])
            self.assertEqual(actual, spec['expected_status'], msg=spec['scenario'])

        code, fb = http_json(self.base_url, 'GET', '/feedback')
        self.assertEqual(code, 200)
        self.assertEqual((fb['total_events'], fb['recorded'], fb['pending_review']), (4, 2, 2))


if __name__ == '__main__':
    unittest.main()
