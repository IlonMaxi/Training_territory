from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import threading

from ..baseline import TfidfIndex, cosine, tokenize
from ..data import read_checked, select

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / 'config.json'
ALLOWED_INTENT_FIELDS = frozenset({'text', 'role'})
ALLOWED_FEEDBACK_FIELDS = frozenset({
    'request_id',
    'record_id',
    'action',
    'actor_role',
    'selected_intent',
    'proposed_intent',
    'note',
})


class ContractError(Exception):
    def __init__(self, code, message, http_status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status

    def to_dict(self):
        return {
            'status': 'error',
            'error': self.code,
            'message': self.message,
        }


def load_config(path=DEFAULT_CONFIG_PATH):
    config_file = Path(path).resolve()
    with open(config_file, encoding='utf-8') as f:
        return json.load(f)


def canonical_sha16(obj):
    canonical = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]


def config_hash(config):
    return canonical_sha16(config)


class KnowledgeNavigatorModule:
    def __init__(self, config, config_dir=None, feedback_log_path=None):
        base_dir = Path(config_dir or DEFAULT_CONFIG_PATH.parent).resolve()
        self.config = config
        self.config_id = str(config['config_id'])
        self.cfg_hash = config_hash(config)
        self.model_name = str(config['model'])
        self.model_version = str(config['model_version'])
        self.data_version = str(config['data_version'])
        self.annotations_version = str(config['annotations_version'])
        self.lexicon_version = str(config['lexicon_version'])
        self.train_split = str(config['train_split'])
        self.required_record_status = str(config['required_record_status'])
        self.k = int(config['k'])
        self.score_digits = int(config['score_digits'])
        self.min_query_chars = int(config['min_query_chars'])
        self.max_query_chars = int(config['max_query_chars'])
        self.max_body_bytes = int(config['max_body_bytes'])
        self.max_note_chars = int(config['max_note_chars'])
        self.allowed_roles = tuple(config['allowed_roles'])
        self.responsible_reviewer_role = str(config['responsible_reviewer_role'])
        self.default_role = str(config['default_role'])
        self.feedback_actions = tuple(config['feedback_actions'])
        self.off_topic_label = str(config['off_topic_label'])
        self.fallback_action = str(config['fallback_action'])
        self.human_decision_required = bool(config['human_decision_required'])
        self.destinations = dict(config['destinations'])
        self._lock = threading.Lock()

        self.data_path = (base_dir / config['data_path']).resolve()
        self.annotations_path = (base_dir / config['annotations_path']).resolve()
        self.lexicon_path = (base_dir / config['lexicon_path']).resolve()
        self.feedback_log_path = (
            Path(feedback_log_path).resolve()
            if feedback_log_path is not None
            else (base_dir / config['feedback_log_path']).resolve()
        )

        rows = read_checked(self.data_path, self.data_version)
        annotations = {row['query_id']: row for row in read_checked(self.annotations_path, self.annotations_version)}
        with open(self.lexicon_path, encoding='utf-8') as f:
            lexicon_obj = json.load(f)
        if str(lexicon_obj.get('version')) != self.lexicon_version:
            raise ValueError('Версия словаря не совпадает с lexicon_version в config.json')

        self.lexicon = lexicon_obj
        self.lexicon_hash = canonical_sha16(lexicon_obj)
        self.mappings = {str(k): str(v) for k, v in lexicon_obj['mappings'].items()}
        self.lexicon_source_ref = f'navigator_lab/lab12/{self.lexicon_path.name}#{self.lexicon_version}'
        self.source_ref = f'navigator_lab/data/{self.data_path.name}#{self.train_split}'

        self.records_by_id = {row['query_id']: dict(row) for row in rows}
        self.annotations_by_id = annotations
        train_rows = select(rows, self.train_split)
        self.index = TfidfIndex(tokenize).fit([row['text'] for row in train_rows])
        self.items = [
            (row['query_id'], row['label'], row['text'], self.index.vector(row['text']))
            for row in train_rows
        ]
        self.record_statuses = {row['query_id']: self.required_record_status for row in train_rows}

    @classmethod
    def from_config(cls, path=DEFAULT_CONFIG_PATH, feedback_log_path=None):
        config_file = Path(path).resolve()
        return cls(load_config(config_file), config_dir=config_file.parent, feedback_log_path=feedback_log_path)

    def set_record_status(self, query_id, status):
        if query_id not in self.record_statuses:
            raise KeyError(f'Запись {query_id} не входит в обучающий индекс train.')
        self.record_statuses[query_id] = str(status)

    def reset_feedback_log(self):
        with self._lock:
            self.feedback_log_path.parent.mkdir(parents=True, exist_ok=True)
            self._write_feedback_events([])

    def _read_feedback_events(self):
        if not self.feedback_log_path.exists():
            return []
        with open(self.feedback_log_path, encoding='utf-8') as f:
            data = json.load(f)
        return list(data.get('events', []))

    def _write_feedback_events(self, events):
        self.feedback_log_path.parent.mkdir(parents=True, exist_ok=True)
        doc = {
            'schema_version': '1.0',
            'model': self.model_name,
            'model_version': self.model_version,
            'data_version': self.data_version,
            'lexicon_version': self.lexicon_version,
            'auto_training_enabled': False,
            'events': events,
        }
        with open(self.feedback_log_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write('\n')

    def feedback_summary(self):
        with self._lock:
            events = self._read_feedback_events()
        pending = sum(1 for e in events if e['review_status'] == 'pending_review')
        recorded = sum(1 for e in events if e['review_status'] == 'recorded')
        return {
            'status': 'ok',
            'total_events': len(events),
            'pending_review': pending,
            'recorded': recorded,
            'auto_training_enabled': False,
            'events': events,
        }

    def health(self):
        summary = self.feedback_summary()
        active_records = sum(1 for v in self.record_statuses.values() if v == self.required_record_status)
        return {
            'status': 'ok',
            'config_id': self.config_id,
            'config_hash': self.cfg_hash,
            'model': self.model_name,
            'model_version': self.model_version,
            'data_version': self.data_version,
            'lexicon_version': self.lexicon_version,
            'lexicon_hash': self.lexicon_hash,
            'train_size': len(self.items),
            'verified_train_size': active_records,
            'vocab_size': len(self.index.idf),
            'feedback_events': summary['total_events'],
            'pending_review_events': summary['pending_review'],
        }

    def parse_raw_body(self, raw_bytes):
        if len(raw_bytes) > self.max_body_bytes:
            raise ContractError(
                'payload_too_large',
                f'Размер тела запроса превышает лимит {self.max_body_bytes} байт.',
            )
        if not raw_bytes:
            raise ContractError('invalid_json', 'Тело запроса пусто; ожидается JSON-объект.')
        try:
            return json.loads(raw_bytes.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ContractError('invalid_json', 'Тело запроса должно быть корректным JSON в кодировке UTF-8.')

    def validate_intent_payload(self, payload):
        if not isinstance(payload, dict):
            raise ContractError('object_required', 'Ожидается JSON-объект с полем text.')
        extra = sorted(set(payload) - ALLOWED_INTENT_FIELDS)
        if extra:
            raise ContractError(
                'unknown_fields',
                f"Недопустимые поля запроса: {', '.join(extra)}. Разрешены только text и role.",
            )
        raw_text = payload.get('text')
        if not isinstance(raw_text, str):
            raise ContractError('text_must_be_string', 'Поле text обязательно и должно быть строкой.')
        cleaned = raw_text.strip()
        if len(cleaned) < self.min_query_chars:
            raise ContractError(
                'empty_query',
                f'После удаления внешних пробелов запрос должен содержать не менее {self.min_query_chars} символа.',
            )
        if len(cleaned) > self.max_query_chars:
            raise ContractError(
                'query_too_long',
                f'Длина запроса после обрезки пробелов не должна превышать {self.max_query_chars} символов.',
            )
        raw_role = payload.get('role')
        if raw_role is None:
            role = self.default_role
        elif not isinstance(raw_role, str) or raw_role not in self.allowed_roles:
            allowed = ', '.join(self.allowed_roles)
            raise ContractError('invalid_role', f'Поле role должно принимать одно из значений: {allowed}.')
        else:
            role = raw_role
        return cleaned, role

    def normalize_with_lexicon(self, text):
        raw_tokens = tokenize(text)
        effective_tokens = []
        applied = []
        exact_known = set()
        lexicon_known = set()
        for tok in raw_tokens:
            if tok in self.index.idf:
                effective_tokens.append(tok)
                exact_known.add(tok)
            elif tok in self.mappings and self.mappings[tok] in self.index.idf:
                canonical = self.mappings[tok]
                effective_tokens.append(canonical)
                lexicon_known.add(canonical)
                applied.append({
                    'token': tok,
                    'canonical': canonical,
                    'source': self.lexicon_source_ref,
                })
        return effective_tokens, applied, exact_known, lexicon_known

    def _vector_from_tokens(self, known_tokens):
        if not known_tokens:
            return {}
        counts = Counter(known_tokens)
        weights = {word: count * self.index.idf[word] for word, count in counts.items()}
        norm = math.sqrt(sum(w * w for w in weights.values()))
        return {word: weight / norm for word, weight in weights.items()} if norm else {}

    def rank_tokens(self, known_tokens):
        query_vec = self._vector_from_tokens(known_tokens)
        if not query_vec:
            return []
        scored = []
        for query_id, label, train_text, vector in self.items:
            if self.record_statuses.get(query_id) != self.required_record_status:
                continue
            score = round(cosine(query_vec, vector), self.score_digits)
            if score > 0:
                scored.append({
                    'query_id': query_id,
                    'label': label,
                    'text': train_text,
                    'score': score,
                    'record_status': self.record_statuses[query_id],
                })
        scored.sort(key=lambda item: (-item['score'], item['query_id']))
        return scored

    def evaluate(self, payload):
        cleaned, role = self.validate_intent_payload(payload)
        known_tokens, applied_lexicon, exact_known, lexicon_known = self.normalize_with_lexicon(cleaned)
        ranking = self.rank_tokens(known_tokens)
        known_set = set(known_tokens)
        req_hash = hashlib.sha256(f'{role}:{cleaned}:{self.cfg_hash}'.encode('utf-8')).hexdigest()[:12]
        request_id = f'req-{req_hash}'

        if not ranking:
            status = 'no_match'
            suggestions = []
            fallback = self.fallback_action
        elif ranking[0]['label'] == self.off_topic_label:
            status = 'off_topic'
            suggestions = []
            fallback = self.fallback_action
        else:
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
            if suggestions:
                status = 'ok'
                fallback = None
            else:
                status = 'fallback'
                fallback = self.fallback_action

        return {
            'request_id': request_id,
            'status': status,
            'model': self.model_name,
            'model_version': self.model_version,
            'data_version': self.data_version,
            'lexicon_version': self.lexicon_version,
            'config_hash': self.cfg_hash,
            'role': role,
            'query': cleaned,
            'applied_lexicon': applied_lexicon,
            'suggestions': suggestions,
            'human_decision_required': self.human_decision_required,
            'fallback_action': fallback,
        }

    def record_feedback(self, payload):
        if not isinstance(payload, dict):
            raise ContractError('object_required', 'Ожидается JSON-объект обратной связи.')
        extra = sorted(set(payload) - ALLOWED_FEEDBACK_FIELDS)
        if extra:
            raise ContractError(
                'unknown_fields',
                f"Недопустимые поля в POST /feedback: {', '.join(extra)}.",
            )

        action = payload.get('action')
        if not isinstance(action, str) or action not in self.feedback_actions:
            allowed_act = ', '.join(self.feedback_actions)
            raise ContractError('invalid_action', f'Поле action должно быть одним из: {allowed_act}.')

        actor_role = payload.get('actor_role')
        if not isinstance(actor_role, str) or actor_role not in self.allowed_roles:
            allowed_r = ', '.join(self.allowed_roles)
            raise ContractError(
                'invalid_actor_role',
                f'В клиентском API поле actor_role должно быть одной из пользовательских ролей: {allowed_r}.',
            )

        request_id = payload.get('request_id')
        if request_id is not None:
            if not isinstance(request_id, str) or not (1 <= len(request_id.strip()) <= 64):
                raise ContractError('invalid_request_id', 'Поле request_id должно быть строкой длины 1..64.')
            request_id = request_id.strip()

        record_id = payload.get('record_id')
        if action in ('correct', 'escalate'):
            if not isinstance(record_id, str) or not record_id.strip():
                raise ContractError('record_id_required', f'Для действия {action} обязательно поле record_id.')
        if record_id is not None:
            if not isinstance(record_id, str) or record_id not in self.records_by_id:
                raise ContractError('unknown_record_id', f'Запись {record_id!r} отсутствует в проверенном реестре данных.')

        note = payload.get('note')
        if note is not None:
            if not isinstance(note, str):
                raise ContractError('invalid_note', 'Поле note должно быть строкой.')
            note = note.strip()
            if len(note) > self.max_note_chars:
                raise ContractError('invalid_note', f'Длина поля note не должна превышать {self.max_note_chars} символов.')
            if not note:
                note = None

        selected_intent = payload.get('selected_intent')
        proposed_intent = payload.get('proposed_intent')
        valid_intents = set(self.destinations) | {self.off_topic_label}

        if action == 'select':
            if proposed_intent is not None:
                raise ContractError('unexpected_field', 'Для действия select поле proposed_intent не передаётся.')
            if not isinstance(selected_intent, str) or selected_intent not in self.destinations:
                raise ContractError('invalid_selected_intent', 'Для select укажите допустимый раздел в selected_intent.')
            dest = self.destinations[selected_intent]
            if actor_role not in dest['roles']:
                raise ContractError(
                    'role_forbidden',
                    f'Раздел {selected_intent} недоступен для роли {actor_role}.',
                    http_status=403,
                )
            review_status = 'recorded'
            reviewer_role = None
            ui_next_step = dest['routes'][actor_role]
            explanation = 'Выбор кнопки подтверждён пользователем и сохранён в журнале событий.'
        elif action == 'reject':
            if selected_intent is not None or proposed_intent is not None:
                raise ContractError('unexpected_field', 'Для действия reject поля selected_intent и proposed_intent не используются.')
            review_status = 'recorded'
            reviewer_role = None
            ui_next_step = self.fallback_action
            explanation = 'Подсказки отклонены пользователем; вместо пустого экрана открыто штатное ручное меню разделов.'
        elif action == 'correct':
            if selected_intent is not None:
                raise ContractError('unexpected_field', 'Для действия correct используйте поле proposed_intent.')
            if not isinstance(proposed_intent, str) or proposed_intent not in valid_intents:
                raise ContractError('invalid_proposed_intent', 'Поле proposed_intent обязательно и должно содержать известное намерение.')
            review_status = 'pending_review'
            reviewer_role = self.responsible_reviewer_role
            ui_next_step = self.fallback_action
            explanation = (
                'Предложенная правка сохранена со статусом pending_review для проверки куратором корпуса. '
                'Текущая модель и метка записи не изменены; пользователь переведён в штатное меню.'
            )
        else:
            if selected_intent is not None or proposed_intent is not None:
                raise ContractError('unexpected_field', 'Для действия escalate поля selected_intent и proposed_intent должны отсутствовать.')
            proposed_intent = None
            review_status = 'pending_review'
            reviewer_role = self.responsible_reviewer_role
            ui_next_step = self.fallback_action
            explanation = (
                'Сомнительная запись отправлена на проверку куратору (pending_review). '
                'Автоматический допуск записи не изменён; пользователь переведён в штатное меню.'
            )

        current_label = self.records_by_id[record_id]['label'] if record_id else None
        with self._lock:
            events = self._read_feedback_events()
            event_id = f'fb-{len(events) + 1:04d}'
            event = {
                'event_id': event_id,
                'request_id': request_id,
                'record_id': record_id,
                'current_record_label': current_label,
                'action': action,
                'actor_role': actor_role,
                'selected_intent': selected_intent,
                'proposed_intent': proposed_intent,
                'note': note,
                'review_status': review_status,
                'reviewer_role': reviewer_role,
                'model_updated': False,
                'dataset_modified': False,
                'model_version': self.model_version,
                'data_version': self.data_version,
                'lexicon_version': self.lexicon_version,
            }
            events.append(event)
            self._write_feedback_events(events)

        return {
            'status': review_status,
            'event_id': event_id,
            'record_id': record_id,
            'current_record_label': current_label,
            'action': action,
            'actor_role': actor_role,
            'selected_intent': selected_intent,
            'proposed_intent': proposed_intent,
            'review_status': review_status,
            'reviewer_role': reviewer_role,
            'model_updated': False,
            'dataset_modified': False,
            'ui_next_step': ui_next_step,
            'explanation': explanation,
        }

    def handle_intent_bytes(self, raw_bytes):
        try:
            payload = self.parse_raw_body(raw_bytes)
            return 200, self.evaluate(payload)
        except ContractError as exc:
            return exc.http_status, exc.to_dict()

    def handle_feedback_bytes(self, raw_bytes):
        try:
            payload = self.parse_raw_body(raw_bytes)
            return 200, self.record_feedback(payload)
        except ContractError as exc:
            return exc.http_status, exc.to_dict()
