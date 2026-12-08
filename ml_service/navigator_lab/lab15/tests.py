from pathlib import Path
import re
import tempfile
import unittest

from .pilot import LAB_DIR, inspect_ui_gaps, run_lab15_pilot


class Lab15UserEvalPilotTests(unittest.TestCase):
    def test_pilot_walkthrough_reproducible_and_grounded_in_real_alpha_api(self):
        with tempfile.TemporaryDirectory() as out_tmp:
            res = run_lab15_pilot(output_dir=out_tmp)
            doc = res['walkthrough_doc']
            summary = res['summary_doc']

            self.assertTrue(doc['is_simulated_pilot'])
            self.assertFalse(doc['real_users_tested'])
            self.assertEqual(doc['sessions_count'], 5)
            self.assertEqual(doc['roles_distribution'], {'client': 3, 'trainer': 2})
            self.assertTrue(doc['integrity_checks']['data_unchanged'])
            self.assertTrue(doc['integrity_checks']['annotations_unchanged'])
            self.assertTrue(doc['integrity_checks']['lexicon_unchanged'])

            sessions = {item['session_id']: item for item in doc['sessions']}
            u1_t1 = sessions['U1']['tasks'][0]
            self.assertEqual(u1_t1['api_response']['status'], 'ok')
            self.assertEqual(u1_t1['api_response']['suggestions'][0]['intent'], 'subscription')
            self.assertEqual(u1_t1['api_response']['suggestions'][0]['score'], 0.707107)
            self.assertFalse(u1_t1['feedback_response']['model_updated'])

            u2_t1 = sessions['U2']['tasks'][0]
            self.assertEqual(u2_t1['api_response']['suggestions'][0]['intent'], 'nutrition')
            self.assertEqual(u2_t1['api_response']['suggestions'][0]['record_status'], 'verified')
            u2_t2 = sessions['U2']['tasks'][1]
            self.assertEqual(u2_t2['api_response']['status'], 'fallback')
            self.assertEqual(u2_t2['api_response']['fallback_mode'], 'role_restricted_manual_menu')

            u3_t2 = sessions['U3']['tasks'][1]
            self.assertEqual(u3_t2['api_response']['status'], 'no_match')
            self.assertEqual(u3_t2['retry_response']['status'], 'no_match')
            self.assertFalse(u3_t2['completed'])
            self.assertEqual(u3_t2['simulated_duration_sec'], 300)

            u4_t1 = sessions['U4']['tasks'][0]
            self.assertEqual(u4_t1['api_response']['suggestions'][0]['intent'], 'clients')
            self.assertEqual(u4_t1['api_response']['suggestions'][0]['score'], 1.0)
            u4_t3 = sessions['U4']['tasks'][2]
            self.assertNotIn('schedule', [item['intent'] for item in u4_t3['api_response']['suggestions']])
            self.assertEqual(u4_t3['feedback_response']['review_status'], 'pending_review')
            self.assertFalse(u4_t3['feedback_response']['model_updated'])
            self.assertEqual(u4_t3['repeat_after_correct']['top_intent'], 'progress')

            u5_t1 = sessions['U5']['tasks'][0]
            self.assertEqual([item['intent'] for item in u5_t1['api_response']['suggestions']], ['schedule', 'chat', 'nutrition'])
            u5_t2 = sessions['U5']['tasks'][1]
            self.assertEqual(u5_t2['api_response']['status'], 'no_match')
            self.assertFalse(u5_t2['completed'])

            self.assertEqual(summary['task_outcomes']['T1_completed'], 5)
            self.assertEqual(summary['task_outcomes']['T2_completed'], 3)
            self.assertEqual(summary['task_outcomes']['T2_total'], 5)
            self.assertEqual(summary['backlog_counts']['P1'], 4)
            self.assertEqual(summary['backlog_counts']['P2'], 2)
            self.assertEqual(summary['new_risk_added'], 'RK9')

    def test_ui_gap_audit_detects_real_alpha_ui_limitations(self):
        gaps = inspect_ui_gaps()
        self.assertEqual(gaps['allowed_client_count'], 10)
        self.assertEqual(gaps['ui_manual_client_count'], 5)
        self.assertIn('settings', gaps['missing_manual_client_intents'])
        self.assertEqual(gaps['allowed_trainer_count'], 10)
        self.assertEqual(gaps['ui_manual_trainer_count'], 4)
        self.assertTrue(gaps['exposes_raw_score_label'])
        self.assertTrue(gaps['exposes_verified_badge'])
        self.assertFalse(gaps['has_correct_button_in_ui'])
        self.assertFalse(gaps['has_reject_button_in_ui'])
        self.assertFalse(gaps['no_match_mentions_russian_only'])

    def test_required_lab15_markdown_artifacts_exist_and_have_no_pii(self):
        required = (
            'research_protocol.md',
            'simulated_notes.md',
            'research_findings.md',
            'documentation_update.md',
            'README.md',
        )
        email_re = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
        phone_re = re.compile(r'\+7\s?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}')

        for name in required:
            path = LAB_DIR / name
            self.assertTrue(path.exists(), msg=f'Отсутствует обязательный файл {name}')
            text = path.read_text(encoding='utf-8')
            self.assertGreater(len(text), 400, msg=f'Файл {name} слишком короткий')
            self.assertIsNone(email_re.search(text), msg=f'В {name} найден email')
            self.assertIsNone(phone_re.search(text), msg=f'В {name} найден телефон')

        protocol = (LAB_DIR / 'research_protocol.md').read_text(encoding='utf-8')
        for marker in ('T1', 'T2', 'T3', '30 дней', 'добровольн', 'U1', 'U5', '0.1.0-alpha', 'согласованию с преподавателем'):
            self.assertIn(marker, protocol)

        notes = (LAB_DIR / 'simulated_notes.md').read_text(encoding='utf-8')
        for marker in ('U1', 'U2', 'U3', 'U4', 'U5', 'O1', 'O8', '300 с', 'Интерпретация', 'симуляц', 'согласованным с преподавателем'):
            self.assertIn(marker, notes)

        findings = (LAB_DIR / 'research_findings.md').read_text(encoding='utf-8')
        for marker in ('B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'P1', 'P2', 'MANUAL_SECTIONS'):
            self.assertIn(marker, findings)

        doc_upd = (LAB_DIR / 'documentation_update.md').read_text(encoding='utf-8')
        for marker in ('Model Card', 'Фрагмент обновлённой Model Card v1.1', 'RK9', 'RK5', 'RK6', 'запрещено объединять', 'опроверг'):
            self.assertIn(marker, doc_upd)

    def test_lab15_diagram_and_cli_artifacts_exist(self):
        self.assertTrue((LAB_DIR / 'user_eval_map.png').exists())
        self.assertGreater((LAB_DIR / 'user_eval_map.png').stat().st_size, 10000)

        from .pilot import PILOT_SUMMARY_PATH, PILOT_WALKTHROUGH_PATH
        self.assertTrue(PILOT_WALKTHROUGH_PATH.exists())
        self.assertTrue(PILOT_SUMMARY_PATH.exists())


if __name__ == '__main__':
    unittest.main()
