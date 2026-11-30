import hashlib
import json
from pathlib import Path

from ..baseline import TfidfIndex, cosine, tokenize
from ..data import read_checked, select

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / 'config.json'
ALLOWED_PAYLOAD_FIELDS = frozenset({'text', 'role'})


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


def config_hash(config):
    canonical = json.dumps(config, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]


class NavigatorModule:
    def __init__(self, config, config_dir=None):
        base_dir = Path(config_dir or DEFAULT_CONFIG_PATH.parent).resolve()
        self.config = config
        self.config_id = str(config['config_id'])
        self.cfg_hash = config_hash(config)
        self.model_name = str(config['model'])
        self.model_version = str(config['model_version'])
        self.data_version = str(config['data_version'])
        self.train_split = str(config['train_split'])
        self.k = int(config['k'])
        self.score_digits = int(config['score_digits'])
        self.min_query_chars = int(config['min_query_chars'])
        self.max_query_chars = int(config['max_query_chars'])
        self.max_body_bytes = int(config['max_body_bytes'])
        self.allowed_roles = tuple(config['allowed_roles'])
        self.default_role = str(config['default_role'])
        self.off_topic_label = str(config['off_topic_label'])
        self.fallback_action = str(config['fallback_action'])
        self.human_decision_required = bool(config['human_decision_required'])
        self.destinations = dict(config['destinations'])

        data_path = (base_dir / config['data_path']).resolve()
        rows = read_checked(data_path, self.data_version)
        train_rows = select(rows, self.train_split)
        self.index = TfidfIndex(tokenize).fit([row['text'] for row in train_rows])
        self.items = [
            (row['query_id'], row['label'], row['text'], self.index.vector(row['text']))
            for row in train_rows
        ]
        self.source_ref = f'navigator_lab/data/{data_path.name}#{self.train_split}'

    @classmethod
    def from_config(cls, path=DEFAULT_CONFIG_PATH):
        config_file = Path(path).resolve()
        return cls(load_config(config_file), config_dir=config_file.parent)

    def health(self):
        return {
            'status': 'ok',
            'config_id': self.config_id,
            'config_hash': self.cfg_hash,
            'model': self.model_name,
            'model_version': self.model_version,
            'data_version': self.data_version,
            'train_size': len(self.items),
            'vocab_size': len(self.index.idf),
        }

    def validate_payload(self, payload):
        if not isinstance(payload, dict):
            raise ContractError('object_required', 'Ожидается JSON-объект с полем text.')
        extra = sorted(set(payload) - ALLOWED_PAYLOAD_FIELDS)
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

    def parse_raw_body(self, raw_bytes):
        if len(raw_bytes) > self.max_body_bytes:
            raise ContractError(
                'payload_too_large',
                f'Размер тела запроса превышает лимит {self.max_body_bytes} байт.',
            )
        if not raw_bytes:
            raise ContractError('invalid_json', 'Тело запроса пусто; ожидается JSON-объект.')
        try:
            decoded = raw_bytes.decode('utf-8')
            return json.loads(decoded)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ContractError('invalid_json', 'Тело запроса должно быть корректным JSON в кодировке UTF-8.')

    def rank(self, query_text):
        query_vec = self.index.vector(query_text)
        if not query_vec:
            return []
        scored = []
        for query_id, label, train_text, vector in self.items:
            score = round(cosine(query_vec, vector), self.score_digits)
            if score > 0:
                scored.append({
                    'query_id': query_id,
                    'label': label,
                    'text': train_text,
                    'score': score,
                })
        scored.sort(key=lambda item: (-item['score'], item['query_id']))
        return scored

    def evaluate(self, payload):
        cleaned, role = self.validate_payload(payload)
        ranking = self.rank(cleaned)
        known_words = set(self.index.known(cleaned))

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
                shared = sorted(known_words & set(tokenize(item['text'])))
                suggestions.append({
                    'intent': intent,
                    'label': dest['label'],
                    'action': dest['action'],
                    'target': dest['routes'][role],
                    'score': item['score'],
                    'matched_query_id': item['query_id'],
                    'matched_text': item['text'],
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
            'status': status,
            'model': self.model_name,
            'model_version': self.model_version,
            'data_version': self.data_version,
            'config_hash': self.cfg_hash,
            'role': role,
            'query': cleaned,
            'suggestions': suggestions,
            'human_decision_required': self.human_decision_required,
            'fallback_action': fallback,
        }

    def handle_payload(self, payload):
        try:
            return 200, self.evaluate(payload)
        except ContractError as exc:
            return exc.http_status, exc.to_dict()

    def handle_raw_bytes(self, raw_bytes):
        try:
            payload = self.parse_raw_body(raw_bytes)
            return 200, self.evaluate(payload)
        except ContractError as exc:
            return exc.http_status, exc.to_dict()
