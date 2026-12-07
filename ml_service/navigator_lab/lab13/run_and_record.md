# Инструкция запуска и записи демонстрации (ЛР 13)

Все команды выполняются из каталога `C:\Users\elfim\Training_territory\ml_service` в среде Python 3.10+ (базовый API и текстовая/asciinema-запись работают на стандартной библиотеке Python; при наличии `Pillow` дополнительно формируется анимированный `walkthrough.gif`).

## 1. Автоматический сквозной прогон и запись демонстрации

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab13 run
python -m navigator_lab.lab13.record_demo
```

Команда `python -m navigator_lab.lab13.record_demo` (и её псевдоним `python -m navigator_lab.lab13 run`):
1. Очищает сессионный журнал `navigator_lab/lab13/runtime/feedback.json` (проверка запуска на чистом состоянии).
2. Поднимает временный локальный HTTP-сервер в обычном режиме, отправляет 6 реальных HTTP-запросов (`GET /health`, `POST /intent`, `POST /feedback`, пустой запрос `400`, `no_match`, `off_topic`) и корректно останавливает его.
3. Поднимает второй временный локальный HTTP-сервер с флагом `--simulate-failure`, отправляет 4 реальных HTTP-запроса (`GET /health`, потерянный синоним -> `fallback`, буквальный запрос -> `fallback` с сохранённой карточкой `subscription`, подтверждение выбора `select` -> `recorded`) и корректно останавливает его.
4. Проверяет неизменность SHA-256 файлов `intents_clean_v2.csv` (`60d80a7acb7eb7fa`) и `lexicon_v1.json` (`95b82eee46b7e7eb`).

Создаваемые артефакты в `navigator_lab/results/lab13/`:
- `walkthrough.json` - полный машиночитаемый протокол всех 10 HTTP-запросов, ответов, задержек и проверок целостности;
- `walkthrough.txt` - читаемая текстовая расшифровка терминального протокола (не требует проигрывателя);
- `walkthrough.cast` - запись терминального вывода в формате asciinema v2 (длительность 25,6 с, воспроизводится совместимым проигрывателем `asciinema play`);
- `walkthrough.gif` - анимированная визуализация записанного терминального протокола.

Автоматическая запись подтверждает воспроизводимость сценария и переходов состояний, но не изображает пользовательское исследование.

## 2. Проверка автотестами на чистых временных данных

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m unittest navigator_lab.lab13.tests -v
python -m unittest discover -s . -p "tests.py" -v
```

Тесты создают изолированный временный каталог для `feedback.json`, проверяют все состояния (`ok`, `recorded`, `empty_query`, `no_match`, `off_topic`, `fallback`), контролируемый отказ `--simulate-failure` и воспроизводимую генерацию `walkthrough.json`, `walkthrough.txt` и `walkthrough.cast` (всего 43 теста по ЛР 7 - ЛР 13).

## 3. Ручная демонстрация в терминале и браузере

Запуск локального Alpha API в обычном режиме (с веб-панелью на `http://127.0.0.1:8767/`):

```powershell
python -m navigator_lab.lab13.server --port 8767
```

Запуск для наглядного показа с автоматическим открытием браузера:

```powershell
python -m navigator_lab.lab13 demo --port 8767
```

Запуск в контролируемом резервном режиме (специально заданный отказ словаря предметных знаний `lexicon_v1.json`):

```powershell
python -m navigator_lab.lab13.server --port 8768 --simulate-failure
```

Флаг `--simulate-failure` моделирует только контролируемый отказ улучшенного компонента (словаря синонимов) и не является доказательством устойчивости ко всем возможным авариям процесса ОС или сети.

Пример ручных HTTP-запросов из второго терминала PowerShell:

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8767/health' -Method Get | ConvertTo-Json -Depth 5

$q = @{ text = 'абонемент'; role = 'client' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8767/intent' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($q)) | ConvertTo-Json -Depth 5

$fb = @{ request_id = 'req-manual-alpha'; record_id = 'Q184'; action = 'select'; actor_role = 'client'; selected_intent = 'subscription' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8767/feedback' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($fb)) | ConvertTo-Json -Depth 5
```
