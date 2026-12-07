import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.request

from ..data import DATA_VERSION, data_hash
from .module import AlphaNavigatorModule, ContractError, DEFAULT_CONFIG_PATH, SIMULATED_FAILURE_REASON
from .record_demo import http_json, record_alpha_walkthrough
from .server import create_server


class AlphaNavigatorModuleTests(unittest.TestCase):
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

    def test_normal_end_to_end_query_and_selection(self):
        health = self.normal.health()
        self.assertEqual(health['mode'], 'normal')
        self.assertTrue(health['lexicon_available'])
        self.assertEqual(health['index_scope'], 'train_only')
        self.assertEqual(health['train_size'], 193)

        resp = self.normal.evaluate({'text': 'абонемент', 'role': 'client'})
        self.assertEqual(resp['status'], 'ok')
        self.assertFalse(resp['degraded'])
        self.assertTrue(resp['human_decision_required'])
        self.assertEqual(resp['suggestions'][0]['intent'], 'subscription')
        self.assertEqual(resp['suggestions'][0]['matched_query_id'], 'Q184')
        self.assertEqual(resp['suggestions'][0]['record_status'], 'verified')
        self.assertEqual(resp['suggestions'][0]['selection_basis'], 'lexicon_normalized')

        fb = self.normal.record_feedback({
            'request_id': resp['request_id'],
            'record_id': 'Q184',
            'action': 'select',
            'actor_role': 'client',
            'selected_intent': 'subscription',
        })
        self.assertEqual(fb['status'], 'recorded')
        self.assertFalse(fb['model_updated'])
        self.assertFalse(fb['dataset_modified'])
        self.assertEqual(fb['ui_next_step'], '/Profile?menu=subscription')

    def test_distinguishes_empty_error_no_match_off_topic_and_fallback(self):
        with self.assertRaises(ContractError) as err_ctx:
            self.normal.evaluate({'text': '   ', 'role': 'client'})
        self.assertEqual(err_ctx.exception.http_status, 400)
        self.assertEqual(err_ctx.exception.code, 'empty_query')

        no_match = self.normal.evaluate({'text': 'my subscription', 'role': 'client'})
        self.assertEqual(no_match['status'], 'no_match')
        self.assertFalse(no_match['degraded'])
        self.assertEqual(no_match['suggestions'], [])
        self.assertEqual(no_match['fallback_action'], 'manual_menu')

        off_topic = self.normal.evaluate({'text': 'погода завтра', 'role': 'client'})
        self.assertEqual(off_topic['status'], 'off_topic')
        self.assertEqual(off_topic['suggestions'], [])
        self.assertEqual(off_topic['fallback_action'], 'manual_menu')

        role_fb = self.normal.evaluate({'text': 'подопечные', 'role': 'client'})
        self.assertEqual(role_fb['status'], 'fallback')
        self.assertEqual(role_fb['fallback_mode'], 'role_restricted_manual_menu')
        self.assertEqual(role_fb['suggestions'], [])

    def test_controlled_failure_mode_behavior(self):
        health = self.degraded.health()
        self.assertEqual(health['mode'], 'fallback')
        self.assertFalse(health['lexicon_available'])
        self.assertEqual(health['degraded_reason'], SIMULATED_FAILURE_REASON)

        with self.assertRaises(ContractError) as err_ctx:
            self.degraded.evaluate({'text': '', 'role': 'client'})
        self.assertEqual(err_ctx.exception.code, 'empty_query')

        syn = self.degraded.evaluate({'text': 'абонемент', 'role': 'client'})
        self.assertEqual(syn['status'], 'fallback')
        self.assertTrue(syn['degraded'])
        self.assertEqual(syn['fallback_mode'], 'manual_menu_only')
        self.assertEqual(syn['suggestions'], [])
        self.assertEqual(syn['applied_lexicon'], [])
        self.assertEqual(syn['fallback_action'], 'manual_menu')

        literal = self.degraded.evaluate({'text': 'цена абонемента', 'role': 'client'})
        self.assertEqual(literal['status'], 'fallback')
        self.assertTrue(literal['degraded'])
        self.assertEqual(literal['fallback_mode'], 'literal_tfidf_only')
        self.assertEqual(literal['suggestions'][0]['intent'], 'subscription')
        self.assertEqual(literal['suggestions'][0]['matched_query_id'], 'Q184')
        self.assertEqual(literal['suggestions'][0]['selection_basis'], 'exact_train_words')

        off = self.degraded.evaluate({'text': 'погода завтра', 'role': 'client'})
        self.assertEqual(off['status'], 'fallback')
        self.assertEqual(off['fallback_mode'], 'off_topic_literal_guard')
        self.assertEqual(off['suggestions'], [])

        role_blocked = self.degraded.evaluate({'text': 'клиенты', 'role': 'client'})
        self.assertEqual(role_blocked['status'], 'fallback')
        self.assertEqual(role_blocked['fallback_mode'], 'role_restricted_manual_menu')

        fb = self.degraded.record_feedback({
            'request_id': literal['request_id'],
            'record_id': 'Q184',
            'action': 'select',
            'actor_role': 'client',
            'selected_intent': 'subscription',
        })
        self.assertEqual(fb['status'], 'recorded')
        self.assertEqual(fb['ui_next_step'], '/Profile?menu=subscription')


class AlphaHTTPAndRecordingTests(unittest.TestCase):
    def test_http_server_normal_and_simulated_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / 'feedback.json'
            srv = create_server(host='127.0.0.1', port=0, feedback_log_path=log_path, simulate_failure=True, quiet=True)
            srv.module.reset_feedback_log()
            host, port = srv.server_address
            base_url = f'http://{host}:{port}'
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                with urllib.request.urlopen(f'{base_url}/', timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn('text/html', resp.headers.get('Content-Type', ''))

                code, health, _ = http_json(base_url, 'GET', '/health')
                self.assertEqual(code, 200)
                self.assertEqual(health['mode'], 'fallback')

                code, err, _ = http_json(base_url, 'POST', '/intent', {'text': '   ', 'role': 'client'})
                self.assertEqual(code, 400)
                self.assertEqual(err['error'], 'empty_query')

                code, body, _ = http_json(base_url, 'POST', '/intent', {'text': 'цена абонемента', 'role': 'client'})
                self.assertEqual(code, 200)
                self.assertEqual(body['status'], 'fallback')
                self.assertEqual(body['suggestions'][0]['intent'], 'subscription')
            finally:
                srv.shutdown()
                srv.server_close()
                th.join(timeout=5)

    def test_record_alpha_walkthrough_generates_reproducible_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / 'results'
            log_path = tmp_path / 'feedback.json'
            res = record_alpha_walkthrough(
                output_dir=out_dir,
                feedback_log_path=log_path,
                make_gif=False,
            )
            self.assertTrue(res['all_passed'])
            art = res['artifact']
            self.assertEqual(len(art['steps']), 10)
            self.assertTrue(art['integrity_checks']['data_unchanged'])
            self.assertEqual(art['integrity_checks']['data_sha_after'], DATA_VERSION)
            self.assertTrue(art['integrity_checks']['lexicon_unchanged'])
            self.assertEqual(art['runtime_feedback_log']['total_events'], 2)
            self.assertEqual(art['runtime_feedback_log']['recorded'], 2)
            self.assertLess(art['metadata']['cast_duration_seconds'], 180.0)

            json_file = out_dir / 'walkthrough.json'
            txt_file = out_dir / 'walkthrough.txt'
            cast_file = out_dir / 'walkthrough.cast'
            self.assertTrue(json_file.exists())
            self.assertTrue(txt_file.exists())
            self.assertTrue(cast_file.exists())

            cast_lines = cast_file.read_text(encoding='utf-8').splitlines()
            header = json.loads(cast_lines[0])
            self.assertEqual(header['version'], 2)
            self.assertGreaterEqual(len(cast_lines), 10)
            for line in cast_lines[1:]:
                event = json.loads(line)
                self.assertEqual(len(event), 3)
                self.assertEqual(event[1], 'o')

            self.assertEqual(
                data_hash(Path(__file__).resolve().parents[1] / 'data' / 'intents_clean_v2.csv'),
                DATA_VERSION,
            )


if __name__ == '__main__':
    unittest.main()
