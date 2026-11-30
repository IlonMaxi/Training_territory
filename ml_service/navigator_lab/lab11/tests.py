import copy
import json
import threading
import unittest
import urllib.error
import urllib.request

from ..baseline import NearestQueryBaseline, TfidfIndex, tokenize
from ..data import DATA_VERSION, data_hash, load_clean, select
from .__main__ import build_showcase_cases, send_http_case
from .module import DEFAULT_CONFIG_PATH, ContractError, NavigatorModule, config_hash, load_config
from .server import create_server


class NavigatorModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_clean()
        cls.train = select(cls.rows, 'train')
        cls.validation = select(cls.rows, 'validation')
        cls.config = load_config(DEFAULT_CONFIG_PATH)
        cls.module = NavigatorModule.from_config(DEFAULT_CONFIG_PATH)
        cls.baseline = NearestQueryBaseline(k=len(cls.train)).fit(cls.train)

    def test_split_and_idf_invariance_to_test_and_validation(self):
        self.assertEqual(data_hash(), DATA_VERSION)
        sizes = [len(select(self.rows, name)) for name in ('train', 'validation', 'test')]
        self.assertEqual(sizes, [193, 63, 58])

        altered_rows = [
            {**row, 'text': 'новый тестовый токен проверка' if row['split'] != 'train' else row['text']}
            for row in self.rows
        ]
        rebuilt = TfidfIndex(tokenize).fit([row['text'] for row in select(altered_rows, 'train')])
        self.assertEqual(set(rebuilt.idf), set(self.module.index.idf))
        for word, value in self.module.index.idf.items():
            self.assertAlmostEqual(rebuilt.idf[word], value, places=12)

    def test_ranking_matches_baseline_and_tie_break(self):
        for row in self.validation:
            expected = self.baseline.neighbors(row['text'])
            actual = self.module.rank(row['text'])
            self.assertEqual(actual, expected)

        synthetic_cfg = copy.deepcopy(self.config)
        resp = self.module.evaluate({'text': 'цена абонемента', 'role': 'client'})
        self.assertTrue(resp['human_decision_required'])
        self.assertEqual(resp['config_hash'], config_hash(synthetic_cfg))

    def test_statuses_ok_off_topic_and_no_match(self):
        ok_resp = self.module.evaluate({'text': 'цена абонемента', 'role': 'client'})
        self.assertEqual(ok_resp['status'], 'ok')
        self.assertIsNone(ok_resp['fallback_action'])
        self.assertEqual(ok_resp['suggestions'][0]['intent'], 'subscription')

        off_resp = self.module.evaluate({'text': 'погода завтра', 'role': 'client'})
        self.assertEqual(off_resp['status'], 'off_topic')
        self.assertEqual(off_resp['suggestions'], [])
        self.assertEqual(off_resp['fallback_action'], 'manual_menu')

        for query in ('my schedule', 'абонемент', '?!...'):
            miss_resp = self.module.evaluate({'text': query, 'role': 'client'})
            self.assertEqual(miss_resp['status'], 'no_match')
            self.assertEqual(miss_resp['suggestions'], [])
            self.assertEqual(miss_resp['fallback_action'], 'manual_menu')

    def test_role_access_filter_and_fallback(self):
        mixed_client = self.module.evaluate({'text': 'прогресс клиентов', 'role': 'client'})
        self.assertEqual(mixed_client['status'], 'ok')
        client_intents = [item['intent'] for item in mixed_client['suggestions']]
        self.assertNotIn('clients', client_intents)
        self.assertIn('progress', client_intents)

        mixed_trainer = self.module.evaluate({'text': 'прогресс клиентов', 'role': 'trainer'})
        trainer_intents = [item['intent'] for item in mixed_trainer['suggestions']]
        self.assertIn('clients', trainer_intents)

        blocked_client = self.module.evaluate({'text': 'клиенты', 'role': 'client'})
        self.assertEqual(blocked_client['status'], 'fallback')
        self.assertEqual(blocked_client['suggestions'], [])
        self.assertEqual(blocked_client['fallback_action'], 'manual_menu')

        blocked_trainer = self.module.evaluate({'text': 'диета', 'role': 'trainer'})
        self.assertEqual(blocked_trainer['status'], 'fallback')
        self.assertEqual(blocked_trainer['suggestions'], [])

        sched_client = self.module.evaluate({'text': 'покажи расписание', 'role': 'client'})
        sched_trainer = self.module.evaluate({'text': 'покажи расписание', 'role': 'trainer'})
        self.assertEqual(sched_client['suggestions'][0]['target'], '/ClientPage#schedule')
        self.assertEqual(sched_trainer['suggestions'][0]['target'], '/TrainerPage#schedule')

    def test_config_has_no_secrets_and_tracks_changes(self):
        serialized = json.dumps(self.config, ensure_ascii=False).lower()
        for forbidden in ('api_key', 'apikey', 'secret', 'password', 'bearer'):
            self.assertNotIn(forbidden, serialized)

        custom_cfg = copy.deepcopy(self.config)
        custom_cfg['k'] = 1
        custom_module = NavigatorModule(custom_cfg, config_dir=DEFAULT_CONFIG_PATH.parent)
        self.assertNotEqual(custom_module.cfg_hash, self.module.cfg_hash)
        full_res = self.module.evaluate({'text': 'когда следующая тренировка', 'role': 'client'})
        self.assertEqual(len(full_res['suggestions']), 3)
        res = custom_module.evaluate({'text': 'когда следующая тренировка', 'role': 'client'})
        self.assertEqual(len(res['suggestions']), 1)

    def test_contract_validation_errors(self):
        boundary_ok = self.module.evaluate({'text': 'а' * 500})
        self.assertEqual(boundary_ok['role'], 'client')
        self.assertEqual(len(boundary_ok['query']), 500)

        invalid_cases = [
            (['расписание'], 'object_required'),
            ('расписание', 'object_required'),
            ({'query': 'расписание'}, 'unknown_fields'),
            ({}, 'text_must_be_string'),
            ({'text': 42}, 'text_must_be_string'),
            ({'text': True}, 'text_must_be_string'),
            ({'text': None}, 'text_must_be_string'),
            ({'text': ''}, 'empty_query'),
            ({'text': '   \n\t  '}, 'empty_query'),
            ({'text': 'а' * 501}, 'query_too_long'),
            ({'text': 'расписание', 'role': 'admin'}, 'invalid_role'),
            ({'text': 'расписание', 'role': 1}, 'invalid_role'),
        ]
        for payload, expected_code in invalid_cases:
            with self.assertRaises(ContractError) as ctx:
                self.module.evaluate(payload)
            self.assertEqual(ctx.exception.code, expected_code)


class NavigatorHTTPServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = create_server(host='127.0.0.1', port=0, quiet=True)
        host, port = cls.httpd.server_address
        cls.base_url = f'http://{host}:{port}'
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)

    def _raw_request(self, method, path, body=None, content_type='application/json; charset=utf-8'):
        headers = {}
        if body is not None:
            headers['Content-Type'] = content_type
        req = urllib.request.Request(f'{self.base_url}{path}', data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode('utf-8'))

    def test_health_and_routing_errors(self):
        with urllib.request.urlopen(f'{self.base_url}/', timeout=5) as root_resp:
            self.assertEqual(root_resp.status, 200)
            self.assertIn('text/html', root_resp.headers.get('Content-Type', ''))

        status, health = self._raw_request('GET', '/health')
        self.assertEqual(status, 200)
        self.assertEqual(health['status'], 'ok')
        self.assertEqual(health['train_size'], 193)
        self.assertEqual(health['vocab_size'], 258)

        status, body = self._raw_request('GET', '/intent')
        self.assertEqual(status, 405)
        self.assertEqual(body['error'], 'method_not_allowed')

        status, body = self._raw_request('POST', '/health', b'{}')
        self.assertEqual(status, 405)
        self.assertEqual(body['error'], 'method_not_allowed')

        status, body = self._raw_request('GET', '/missing')
        self.assertEqual(status, 404)
        self.assertEqual(body['error'], 'not_found')

        status, body = self._raw_request('POST', '/intent', b'\xff\xfe')
        self.assertEqual(status, 400)
        self.assertEqual(body['error'], 'invalid_json')

    def test_all_showcase_cases_pass_over_http(self):
        for spec in build_showcase_cases():
            result = send_http_case(self.base_url, spec)
            self.assertTrue(result['passed'], msg=f"Сбой в сценарии {spec['case']}: {result}")


if __name__ == '__main__':
    unittest.main()
