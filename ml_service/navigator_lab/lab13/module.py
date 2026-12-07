import hashlib
from pathlib import Path

from ..baseline import tokenize
from ..lab12.module import ContractError, KnowledgeNavigatorModule, load_config

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / 'config.json'
SIMULATED_FAILURE_REASON = 'lexicon_unavailable_simulated'


class AlphaNavigatorModule(KnowledgeNavigatorModule):
    def __init__(self, config, config_dir=None, feedback_log_path=None, simulate_failure=False):
        super().__init__(config, config_dir=config_dir, feedback_log_path=feedback_log_path)
        self.alpha_version = str(config.get('alpha_version', '0.1.0-alpha'))
        self.simulate_failure = bool(simulate_failure)

    @classmethod
    def from_config(cls, path=DEFAULT_CONFIG_PATH, feedback_log_path=None, simulate_failure=False):
        config_file = Path(path).resolve()
        return cls(
            load_config(config_file),
            config_dir=config_file.parent,
            feedback_log_path=feedback_log_path,
            simulate_failure=simulate_failure,
        )

    def health(self):
        base = super().health()
        base.update({
            'alpha_version': self.alpha_version,
            'mode': 'fallback' if self.simulate_failure else 'normal',
            'simulate_failure': self.simulate_failure,
            'lexicon_available': not self.simulate_failure,
            'degraded_reason': SIMULATED_FAILURE_REASON if self.simulate_failure else None,
            'index_scope': 'train_only',
        })
        return base

    def _build_suggestions(self, ranking, role, known_set, exact_known, lexicon_known):
        suggestions = []
        seen_intents = set()
        for item in ranking:
            intent = item['label']
            if intent == self.off_topic_label or intent in seen_intents:
                continue
            dest = self.destinations.get(intent)
            if dest is None:
                continue
            if role not in dest['roles']:
                seen_intents.add(intent)
                continue
            seen_intents.add(intent)
            item_words = set(tokenize(item['text']))
            shared = sorted(known_set & item_words)
            used_lexicon = bool(set(shared) & lexicon_known) and not (set(shared) <= exact_known)
            basis = 'lexicon_normalized' if used_lexicon else 'exact_train_words'
            suggestions.append({
                'intent': intent,
                'label': dest['label'],
                'action': dest['action'],
                'target': dest['routes'][role],
                'score': item['score'],
                'matched_query_id': item['query_id'],
                'matched_text': item['text'],
                'record_status': item['record_status'],
                'selection_basis': basis,
                'shared_words': shared,
                'source': self.source_ref,
            })
            if len(suggestions) == self.k:
                break
        return suggestions

    def _evaluate_degraded(self, cleaned, role):
        raw_tokens = tokenize(cleaned)
        known_tokens = [tok for tok in raw_tokens if tok in self.index.idf]
        known_set = set(known_tokens)
        ranking = self.rank_tokens(known_tokens)
        req_hash = hashlib.sha256(f'fallback:{role}:{cleaned}:{self.cfg_hash}'.encode('utf-8')).hexdigest()[:12]
        request_id = f'req-{req_hash}'

        if not ranking:
            suggestions = []
            fallback_mode = 'manual_menu_only'
            message = (
                'Словарь синонимов временно недоступен; по буквальному поиску совпадений нет. '
                'Уточните формулировку или откройте раздел через штатное ручное меню.'
            )
        elif ranking[0]['label'] == self.off_topic_label:
            suggestions = []
            fallback_mode = 'off_topic_literal_guard'
            message = (
                'Словарь синонимов временно недоступен; буквальный поиск отнёс запрос к посторонним (other). '
                'Доступно штатное ручное меню.'
            )
        else:
            suggestions = self._build_suggestions(ranking, role, known_set, known_set, set())
            if suggestions:
                fallback_mode = 'literal_tfidf_only'
                message = (
                    'Словарь синонимов временно недоступен; использован резервный буквальный TF-IDF. '
                    'Можно подтвердить найденную карточку или перейти в штатное ручное меню.'
                )
            else:
                fallback_mode = 'role_restricted_manual_menu'
                message = (
                    'Словарь синонимов временно недоступен, а буквальные совпадения закрыты для текущей роли. '
                    'Откройте доступный раздел через штатное ручное меню.'
                )

        return {
            'request_id': request_id,
            'status': 'fallback',
            'mode': 'fallback',
            'degraded': True,
            'degraded_reason': SIMULATED_FAILURE_REASON,
            'fallback_mode': fallback_mode,
            'message': message,
            'model': self.model_name,
            'model_version': self.model_version,
            'alpha_version': self.alpha_version,
            'data_version': self.data_version,
            'lexicon_version': self.lexicon_version,
            'lexicon_available': False,
            'config_hash': self.cfg_hash,
            'role': role,
            'query': cleaned,
            'applied_lexicon': [],
            'suggestions': suggestions,
            'human_decision_required': self.human_decision_required,
            'fallback_action': self.fallback_action,
        }

    def evaluate(self, payload):
        cleaned, role = self.validate_intent_payload(payload)
        if self.simulate_failure:
            return self._evaluate_degraded(cleaned, role)

        result = super().evaluate(payload)
        if result['status'] == 'ok':
            fallback_mode = None
            message = 'Найдены доступные карточки разделов. Подтвердите переход или отправьте обратную связь.'
        elif result['status'] == 'no_match':
            fallback_mode = None
            message = 'Слов запроса нет ни в обучающем индексе train, ни в словаре знаний. Уточните запрос или откройте ручное меню.'
        elif result['status'] == 'off_topic':
            fallback_mode = None
            message = 'Запрос отнесён к категории вне темы платформы (other). Переход не выполняется; открыто ручное меню.'
        else:
            fallback_mode = 'role_restricted_manual_menu'
            message = 'Найденные разделы недоступны для выбранной роли. Используйте штатное ручное меню.'

        result.update({
            'mode': 'normal',
            'degraded': False,
            'degraded_reason': None,
            'fallback_mode': fallback_mode,
            'message': message,
            'alpha_version': self.alpha_version,
            'lexicon_available': True,
        })
        return result


__all__ = [
    'AlphaNavigatorModule',
    'ContractError',
    'DEFAULT_CONFIG_PATH',
    'SIMULATED_FAILURE_REASON',
    'load_config',
]
