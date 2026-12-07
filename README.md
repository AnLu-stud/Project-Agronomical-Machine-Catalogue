# Каталог сельхозтехники

В репозитории есть модели каталога, первая миграция и синтетические данные для локальной SQLite. Описание системы находится в [документе об архитектуре](docs/architecture.md).

## Подготовка базы данных

Из корня репозитория в PowerShell с Python 3.14 выполните следующие команды.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_catalog
```

Файл `db.sqlite3` создаётся в корне репозитория. При необходимости задайте другой путь через переменную окружения `CATALOG_DB_PATH`. Команда `seed_catalog` добавляет три опубликованные карточки и один черновик. Повторный запуск сохраняет уже загруженные записи без дублирования. У демонстрационного владельца отключён вход.

Чтобы проверить связи на одной из опубликованных карточек, откройте Django shell.

```powershell
.\.venv\Scripts\python.exe manage.py shell
```

```python
from catalog.models import Machine, MachineStatus

machine = Machine.objects.select_related("manufacturer", "category").get(
    model_name="Заря Т-120", status=MachineStatus.PUBLISHED
)
print(machine.model_name, machine.manufacturer.name, machine.category.name)
print(list(machine.characteristics.values_list("name", "value", "unit")))
```
