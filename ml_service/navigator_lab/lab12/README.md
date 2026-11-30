# Интеграция слоя знаний и human-in-the-loop (ЛР 12)

Расширение минимального модуля ИИ-навигатора Training Territory из ЛР 11 предметным словарём `lexicon_v1.json` (K2), проверкой статуса эталонов `record_status == "verified"` и ролевого доступа (K1), а также контуром обратной связи `POST /feedback` без автоматического переобучения (K3).

## Запуск и проверка (из папки `ml_service`, Python 3.10+, без сторонних пакетов)

Для наглядного показа в браузере одной командой (сервер сам откроет `http://127.0.0.1:8766/`):

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab12 demo
```

Для автоматического прогона всех сценариев и тестов:

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab12 run
python -m unittest navigator_lab.lab12.tests -v
```

Команда `run` поднимает локальный HTTP-сервер, очищает сессионный журнал `navigator_lab/lab12/runtime/feedback.json`, выполняет 9 сценариев (`POST /intent` со словарём знаний и ролевым фильтром, `select`, `reject`, `correct`, `escalate`, проверку запрета чужой роли `403` и запрета роли `curator` без аутентификации `400`), проверяет неизменность SHA-256 корпуса `intents_clean_v2.csv` (`60d80a7acb7eb7fa`) и словаря `lexicon_v1.json` (`95b82eee46b7e7eb`) и записывает полный отчёт в `navigator_lab/results/lab12/feedback_examples.json` (SHA-256/16 `740c5106d24ad05e`).

## Ручная проверка через локальный HTTP-сервер

В первом терминале PowerShell:

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab12.server --port 8766
```

Во втором терминале PowerShell:

```powershell
$q = @{ text = 'абонемент'; role = 'client' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8766/intent' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($q)) | ConvertTo-Json -Depth 5

$fb = @{ request_id = 'req-manual-1'; record_id = 'Q012'; action = 'correct'; actor_role = 'client'; proposed_intent = 'nutrition'; note = 'проверка pending_review' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8766/feedback' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($fb)) | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri 'http://127.0.0.1:8766/feedback' -Method Get | ConvertTo-Json -Depth 5
```

## Материалы ЛР 12 (относительно `navigator_lab/lab12/`)

| Материал | Файл |
|---|---|
| Слой знаний и предметный словарь v1.0 | `knowledge_layer.md`, `lexicon_v1.json` |
| Схема потока и протокол обратной связи | `feedback_protocol.md` |
| Прототип API и конфигурация | `module.py`, `server.py`, `__main__.py`, `config.json` |
| Примеры исправления и эскалации | `correction_and_escalation.md`, `../results/lab12/feedback_examples.json` |
| Политика проверки и защита данных | `review_policy.md` |
| Автотесты `unittest` | `tests.py` |
