# Каталог сельхозтехники

В репозитории есть публичный API каталога, модели и синтетические данные для локальной SQLite. Описание системы находится в [документе об архитектуре](docs/architecture.md).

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

## Публичный API

После подготовки базы запустите сервер из корня репозитория.

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Сервер доступен по адресу [http://127.0.0.1:8000](http://127.0.0.1:8000/api/machines/). Запросы выполняются без входа.

| Запрос | Результат |
| --- | --- |
| `GET /api/machines/` | Список опубликованных карточек с названием модели, категорией и производителем |
| `GET /api/machines/<id>/` | Опубликованная карточка с характеристиками. Для черновика или отсутствующей карточки возвращается `404` |
| `GET /api/categories/` | Категории с полями `id` и `name` |
| `GET /api/manufacturers/` | Производители с полями `id` и `name` |

У списка карточек есть необязательные параметры `search`, `category` и `manufacturer`. `search` ищет по части названия модели без учёта регистра, включая кириллицу. Для фильтров передавайте идентификаторы из справочников. При совместном использовании запрос возвращает карточки, удовлетворяющие всем условиям. Для некорректного идентификатора фильтра возвращается `400`, а для неизвестного положительного идентификатора результат будет пустым.

Пример поиска моделей «Заря» на демонстрационных данных.

```http
GET /api/machines/?search=%D0%B7%D0%B0%D1%80%D1%8F
```
