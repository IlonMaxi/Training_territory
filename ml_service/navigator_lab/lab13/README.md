# Alpha-демонстратор ИИ-навигатора Training Territory (ЛР 13)

Объединение автономного TF-IDF модуля ЛР 11 (`baseline.py`, `intents_clean_v2.csv`), слоя предметных знаний и контура обратной связи ЛР 12 (`lexicon_v1.json`, правила допуска `K1 - K3`, `POST /feedback`) в воспроизводимую alpha-версию с контролируемым резервным режимом `--simulate-failure` и автоматической записью реального HTTP-протокола.

## Быстрый запуск (из `ml_service`, Python 3.10+)

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab13 run
python -m navigator_lab.lab13.record_demo
python -m unittest navigator_lab.lab13.tests -v
```

Ручной запуск локального Alpha API и демо-панели в браузере:

```powershell
python -m navigator_lab.lab13.server --port 8767
python -m navigator_lab.lab13.server --port 8768 --simulate-failure
```

## Материалы ЛР 13 (относительно `navigator_lab/lab13/`)

| Требуемый материал | Файл |
|---|---|
| Alpha API и модуль с контролируемым `fallback` | `server.py`, `module.py`, `config.json`, `ui.py`, `__main__.py` |
| Сценарий показа от начала до конца | `walkthrough.md` |
| Скрипт и артефакты записи демонстрации | `record_demo.py`, `../results/lab13/walkthrough.cast`, `walkthrough.txt`, `walkthrough.json`, `walkthrough.gif` |
| Инструкция запуска и записи | `run_and_record.md` |
| Список известных ограничений | `limitations.md` |
| Автотесты `unittest` | `tests.py` |
