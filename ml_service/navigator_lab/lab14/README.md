# Model Card и риск-реестр ИИ-навигатора Training Territory (ЛР 14)

Комплект документации и воспроизводимого аудита ограничений и рисков для alpha-версии ИИ-навигатора Training Territory (`0.1.0-alpha`, `word_tfidf_plus_lexicon` v1.1, `config_id = lab13-alpha-v1`, `intents_clean_v2.csv` `60d80a7acb7eb7fa`, `lexicon_v1.json` `95b82eee46b7e7eb`).

## Быстрый запуск аудита и тестов (из `ml_service`, Python 3.10+)

```powershell
cd C:\Users\elfim\Training_territory\ml_service
python -m navigator_lab.lab14 run
python -m unittest navigator_lab.lab14.tests -v
python -m unittest discover -s . -p "tests.py" -v
```

## Материалы сдачи ЛР 14 (относительно `navigator_lab/lab14/`)

| Требуемый материал | Файл |
|---|---|
| Model Card v1 | `model_card.md` |
| Реестр рисков | `risk_register.md` |
| Примеры ограничений и сегменты деградации | `failure_examples.md` |
| Принятые меры, трассировка и открытые риски | `mitigations.md` |
| Скрипт воспроизводимого аудита и артефакты | `audit.py`, `__main__.py`, `../results/lab14/limitation_examples.json`, `../results/lab14/audit_summary.json` |
| Автотесты проверок ограничений и мер высоких рисков | `tests.py` |
