# Каталог сельхозтехники

В репозитории есть публичный каталог на React, API Django REST Framework и синтетические данные для локальной SQLite. Описание системы находится в [документе об архитектуре](docs/architecture.md).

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

## Запуск каталога

После подготовки базы запустите Django из корня репозитория.

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Во втором терминале из того же каталога установите зависимости и запустите React. Подойдёт Node.js 20.19+ в ветке 20 или Node.js 22.12 и новее.

```powershell
npm ci --prefix frontend
npm run dev --prefix frontend
```

Откройте [каталог на порту 5173](http://127.0.0.1:5173/). Выберите категорию сверху или примените фильтры по названию, производителю, мощности и приводу слева. Результаты можно отсортировать по названию и переключить между плитками и списком. При возврате из карточки сохраняются фильтры и вид каталога.

Для проверки собранного интерфейса выполните `npm run build --prefix frontend`, затем `npm run preview --prefix frontend`. [Предпросмотр на порту 4173](http://127.0.0.1:4173/) использует тот же Django-сервер.

## Рабочее место редактора

Выполните `migrate`, чтобы создать таблицу сессий в существующей базе. Для создания локальной учётной записи редактора выполните следующий код в `.\.venv\Scripts\python.exe manage.py shell`.

```python
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

editor = get_user_model().objects.create_user(username="editor")
group, _ = Group.objects.get_or_create(name="Editors")
editor.groups.add(group)
```

Выйдите из Django shell и задайте пароль. Команда запросит его интерактивно.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword editor
```

Запустите Django и React, откройте [рабочее место редактора](http://127.0.0.1:5173/editor) или нажмите «Редактору» в шапке каталога. После входа можно создавать черновики, выбирать категорию и производителя из справочников, менять характеристики и удалять свои черновики. Публичный каталог показывает только опубликованные карточки.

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
| `GET /api/machine-filters/` | Варианты привода из опубликованных карточек в массиве `drives` |

У списка карточек есть необязательные параметры `search`, `category` и `manufacturer`. `search` ищет по части названия модели без учёта регистра, включая кириллицу. Для фильтров передавайте идентификаторы из справочников. При совместном использовании запрос возвращает карточки, удовлетворяющие всем условиям. Для некорректного идентификатора фильтра возвращается `400`, а для неизвестного положительного идентификатора результат будет пустым.

`min_power` и `max_power` задают включительные границы мощности двигателя в лошадиных силах. В выборку по мощности попадают карточки с числовым значением характеристики «Мощность двигателя» в этих единицах. `drive` принимает один из вариантов из справочника приводов. `summary=true` добавляет к каждой записи поле `primary_characteristic` с первой характеристикой или `null`.

Пример поиска моделей «Заря» на демонстрационных данных.

```http
GET /api/machines/?search=%D0%B7%D0%B0%D1%80%D1%8F
```

## Использование ИИ

С помощью Codex подготовлен [промежуточный отчёт по семестровому проекту](docs/coursework-report.md). Текст сверен с требованиями дисциплины, моделями Django и маршрутами API. При доработке уточнены границы прототипа и результаты проверок. Выполнены 11 серверных тестов, сборка интерфейса и проверка сценария поиска на временной SQLite с демонстрационными данными.
