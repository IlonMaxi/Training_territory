# Минимальный ML-модуль ИИ-навигатора Training Territory (ЛР 11)

Автономный воспроизводимый компонент для подбора до трёх доступных кнопок-подсказок разделов фитнес-платформы по короткому русскоязычному запросу (реализация архитектурного решения ADR-01 из ЛР 10).

## Требования к окружению и установка

- **Версия Python:** CPython `3.10` или новее (проверено на `Python 3.10.9`, Windows).
- **Внешние зависимости:** не требуются (используется только стандартная библиотека Python, включая `http.server`).
- **Секреты и API-ключи:** отсутствуют; модель и данные полностью локальны.
- **Рабочая папка для всех команд:** `ml_service` внутри репозитория `Training_territory`.

Переход в рабочую папку:

```powershell
cd C:\Users\elfim\Training_territory\ml_service
```

## Команды запуска и воспроизведения

### Быстрый показ в браузере (наглядная демо-панель)

```powershell
python -m navigator_lab.lab11 demo
```

Команда поднимает локальный сервер на `http://127.0.0.1:8765/` и автоматически открывает в браузере русскую панель проверки с переключателем ролей (`client` / `trainer`), готовыми кнопками позитивных и ошибочных входов и просмотром сырого JSON.

### 1. Сквозной прогон контрольных примеров и запись `api_examples.json`

```powershell
python -m navigator_lab.lab11 run
```

Команда проверяет SHA-256 набора `data/intents_clean_v2.csv` (`60d80a7acb7eb7fa`), строит словесный TF-IDF индекс по 193 фразам `train` (258 слов), поднимает локальный HTTP-сервер на свободном порту `127.0.0.1`, выполняет 18 позитивных, граничных и негативных HTTP-запросов и сохраняет полные ответы в `navigator_lab/results/lab11/api_examples.json` (SHA-256/16 `92cadc6decd8d774`).

### 2. Проверка одиночного запроса в отдельном процессе (без ручных шагов)

```powershell
python -m navigator_lab.lab11 query --text "когда следующая тренировка" --role client
```

Ожидаемый результат - JSON со статусом `http_status: 200`, `status: "ok"`, `human_decision_required: true` и тремя карточками разделов (`schedule`, `subscription`, `workout`).

### 3. Запуск модульных и контрактных тестов `unittest`

```powershell
python -m unittest navigator_lab.lab11.tests -v
```

Для полной регрессионной проверки вместе с тестами ЛР 7-8:

```powershell
python -m unittest discover -s . -p "tests.py" -v
```

Ожидаемый результат: `Ran 8 tests ... OK` (или `Ran 32 tests ... OK` для полного набора).

### 4. Запуск локального HTTP-сервера и запрос из другого терминала PowerShell

В первом терминале PowerShell (из папки `ml_service`):

```powershell
python -m navigator_lab.lab11.server --port 8765
```

Во втором терминале PowerShell:

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8765/health' -Method Get

$body = @{ text = 'цена абонемента'; role = 'client' } | ConvertTo-Json
$bytes = [Text.Encoding]::UTF8.GetBytes($body)
Invoke-RestMethod -Uri 'http://127.0.0.1:8765/intent' -Method Post -ContentType 'application/json; charset=utf-8' -Body $bytes
```

Ожидаемый ответ `POST /intent`: `status = ok`, `model = word_tfidf_nearest_query`, `model_version = 1.0`, `data_version = 60d80a7acb7eb7fa`, `human_decision_required = True` и карточка раздела `subscription` («Подписка и оплата», маршрут `/Profile?menu=subscription`, `score = 0.707107`). Оценка `score` выражает косинусное сходство TF-IDF векторов, а не вероятность правильности ответа.

Остановить сервер: `Ctrl+C`.

## Конфигурация эксперимента

Файл `navigator_lab/lab11/config.json` (`config_id = lab11-alpha-v1`, `config_hash = 269169cc30ae2efa`) хранит параметры вне кода:

- `k = 3` - максимальное число кнопок-подсказок;
- `min_query_chars = 1`, `max_query_chars = 500`, `max_body_bytes = 4096` - ограничения входа;
- `model = word_tfidf_nearest_query`, `model_version = 1.0`, `data_version = 60d80a7acb7eb7fa`;
- `allowed_roles = ["client", "trainer"]`, `default_role = "client"` и карта разделов `destinations` (`clients` доступен только `trainer`, `nutrition` - только `client`).

Любое изменение параметров в `config.json` автоматически меняет `config_hash` в ответах сервера и `/health`, фиксируя новую конфигурацию эксперимента.

## Состав материалов для сдачи (относительно `navigator_lab/lab11/`)

| Требуемый материал | Файл |
|---|---|
| Запускаемый модуль и точка входа | `module.py`, `__main__.py`, `server.py` |
| Контракт компонента | `contract.md` |
| Конфигурация без секретов | `config.json` |
| Набор сложных случаев | `cases.md` |
| Автотесты `unittest` | `tests.py` |
| Примеры фактических входов и выходов | `../results/lab11/api_examples.json` |
| README модуля | `module_readme.md` |
