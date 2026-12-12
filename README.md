# ДЗ 6. Статический анализ и CI

Python 3.11, JDK 17+, свободный порт 7000. Сервер запускается автоматически.

- Windows — `check.cmd` из корня проекта.
- В активном окружении — `python -m pip install -r requirements-dev.txt`, затем `python checks.py`.
- Только тесты — `python -m pytest -q`.

На push и pull_request GitHub Actions проверяет проект и публикует сводку. Артефакт `static-analysis` содержит вывод команд `report.md` и разбор `ANALYSIS.md`. В `baseline.zip` сохранены исходники, тесты и настройки для сравнения.

Артефакт `HW6-LMS` содержит проект из проверенного коммита, ссылку на репозиторий и обе части отчёта.
