# CertHub — сервис управления SSL-сертификатами

Приложение для учета организаций, их доменов и выпущенных для них
SSL-сертификатов с контролем сроков действия. Консольная версия
(ПР1–ПР3) дополнена веб-интерфейсом на Django (ПР5), страницы которого
формируются шаблонами Django (ПР6). В ПР7 добавлены SQLite и ручные
SQL-запросы. В ПР9 данные перенесены в Django ORM, в ПР10 настроены
административная панель и анализ запросов, а в ПР11 реализованы формы
фильтрации, выпуска, редактирования и отзыва сертификатов.

## Используемые технологии

- Python 3.11;
- Django 5.2 — веб-фреймворк;
- Django Template Language (DTL) — шаблоны страниц;
- HTML5 — разметка веб-страниц;
- CSS3 и Bootstrap 5.3 — оформление страниц, собственные стили проекта;
- JavaScript — небольшое поведение интерфейса;
- SQLite, SQL и Django ORM — хранение, связи, миграции и запросы;
- Django Admin и Django Debug Toolbar — управление и анализ запросов;
- JSON — исходные данные и хранилище консольной версии;
- pytest — автоматизированные тесты;
- flake8 — проверка качества кода.

## Назначение

CertHub помогает вести учет SSL-сертификатов: для каких доменов они
выпущены, какой организации принадлежат и когда истекает их срок
действия. Сервис заранее предупреждает об истекающих сертификатах,
чтобы сайт не остался без защищенного соединения.

## Целевая аудитория

Системные администраторы и DevOps-инженеры компаний, у которых много
доменов, а также сотрудники хостинг-провайдеров и удостоверяющих центров,
сопровождающие сертификаты клиентов.

## Предметная область

Организация владеет доменами. Для домена выпускается SSL-сертификат
определенного типа (DV, OV, EV) на ограниченный срок.

## Основные сущности (классы)

Все классы находятся в пакете `models/`. Классы `Organization`, `Domain` и
`Certificate` наследуют базовый класс `Entity` (идентификатор `id` и метод
`to_dict()`); хранилище сохраняет объекты любого из них одной функцией
`save_objects()` — это пример полиморфизма.

### Organization — организация (`models/organizations.py`)

Атрибуты: `id`, `name`, `inn`, `email`. ИНН инкапсулирован: свойство
`inn` проверяет формат (10 или 12 цифр) при каждом изменении.

Методы: `validate_inn()` (`@staticmethod`), `from_data()` (`@classmethod`),
`to_dict()`, `__str__()`.

### Domain — домен (`models/domains.py`)

Атрибуты: `id`, `name`, `organization` (объект `Organization` — владелец).
Имя домена приводится к нижнему регистру и проверяется свойством `name`.

Методы: `is_valid_name()` (`@staticmethod`), `zone` (свойство — доменная
зона), `belongs_to()` — принадлежит ли домен организации, `to_dict()`,
`__str__()`.

### Validity — срок действия (`models/validity.py`)

Атрибуты: `valid_from`, `valid_to` (даты). Своего идентификатора не имеет:
существует только в составе сертификата.

Методы:

- `is_valid_term()` (`@staticmethod`) — срок от 1 до 398 дней;
- `from_days()`, `from_data()` (`@classmethod`) — создание срока;
- `days_total` (свойство), `days_left()` — длительность и остаток дней;
- `has_started()`, `is_expired()`, `is_expiring()`, `contains()` — состояние срока на дату;
- `overlaps()` — пересечение с другим сроком;
- `next_start()` — дата начала следующего срока (продление);
- `to_dict()`, `__str__()`.

### Certificate — сертификат (`models/certificates.py`)

Атрибуты: `id`, `serial_number`, `cert_type` (DV/OV/EV), `domain`
(объект `Domain`), `organization` (объект `Organization` — заказчик),
`validity` (объект `Validity`), `is_revoked`.

Методы:

- `revoke()` — отзыв;
- `is_valid_on()` — защищает ли сертификат домен в указанный день;
- `blocks()` — мешает ли выпуску нового сертификата на заданный срок;
- `get_status()`, `get_status_title()` — статус: еще не действует,
  действует, скоро истекает, истек, отозван;
- `days_left()`, `to_dict()`, `__str__()`.

### Взаимодействие объектов

```
Certificate
├── domain ──────→ Domain ──→ organization ──→ Organization
├── organization ─→ Organization
└── validity ────→ Validity
```

Данные связанных объектов доступны напрямую: `certificate.domain.name`,
`certificate.organization.inn`, `certificate.validity.valid_to`.
Функции модулей работают с коллекциями `List[Organization]`,
`List[Domain]`, `List[Certificate]`.

## Правила предметной области

- сертификат выпускается только организации — владельцу домена;
- срок действия — от 1 до 398 дней;
- у домена не может быть двух неотозванных сертификатов с пересекающимся
  сроком действия;
- за 30 дней до окончания срока сертификат считается истекающим;
- продление — выпуск нового сертификата, начинающего действовать на
  следующий день после окончания старого;
- отозванный сертификат не защищает домен и не мешает выпуску нового.

## Возможности

- просмотр и добавление организаций (с проверкой ИНН);
- просмотр доменов, поиск по имени, отбор по зоне, добавление;
- просмотр сертификатов, упорядоченных по дате окончания, со статусом;
- проверка сертификатов домена и текущего срока действия;
- выпуск, продление и отзыв сертификатов;
- список сертификатов, требующих продления;
- хранение данных между запусками в JSON-файлах.

## Хранение данных

Исходные данные проекта лежат в JSON-файлах; с ними работает консольная
версия (`main.py`), а скрипт `db/import_json.py` переносит их в базу
SQLite, из которой получает данные веб-интерфейс. Django ORM и формы
еще не используются.

- `data/organizations.json` — организации;
- `data/domains.json` — домены (`organization_id` — владелец);
- `data/certificates.json` — сертификаты (`domain_id`, `organization_id`,
  `valid_from`, `valid_to`, `is_revoked`);
- `data/certhub.sqlite` — база данных SQLite (создается из JSON).

При загрузке JSON консольной версией данные превращаются в объекты
и связи восстанавливаются по идентификаторам; при сохранении объекты
превращаются обратно в данные. Если связанный объект не найден, запись
пропускается с предупреждением.

## База данных SQLite (ПР7)

### Структура таблиц

Таблица `organizations` — организации:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | первичный ключ |
| `name` | TEXT, NOT NULL | название |
| `inn` | TEXT, NOT NULL, UNIQUE | ИНН (10 или 12 цифр) |
| `email` | TEXT, NOT NULL | e-mail для уведомлений |

Таблица `domains` — домены:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | первичный ключ |
| `name` | TEXT, NOT NULL, UNIQUE | доменное имя |
| `organization_id` | INTEGER, NOT NULL | внешний ключ → `organizations.id` (владелец) |

Таблица `certificates` — сертификаты:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | первичный ключ |
| `serial_number` | TEXT, NOT NULL, UNIQUE | серийный номер |
| `cert_type` | TEXT, NOT NULL, CHECK DV/OV/EV | тип сертификата |
| `domain_id` | INTEGER, NOT NULL | внешний ключ → `domains.id` |
| `organization_id` | INTEGER, NOT NULL | внешний ключ → `organizations.id` (заказчик) |
| `valid_from` | TEXT, NOT NULL | начало срока, ГГГГ-ММ-ДД |
| `valid_to` | TEXT, NOT NULL, CHECK > valid_from | окончание срока, ГГГГ-ММ-ДД |
| `is_revoked` | INTEGER, NOT NULL, DEFAULT 0 | признак отзыва: 0 — нет, 1 — отозван |

Связи: одна организация владеет несколькими доменами; у домена может
быть несколько сертификатов; каждый сертификат относится к одному домену
и одной организации. Даты хранятся строками ГГГГ-ММ-ДД, поэтому их можно
сравнивать и сортировать средствами SQL.

### Файлы слоя базы данных

- `sql/schema.sql` — команды `CREATE TABLE` с первичными и внешними
  ключами и ограничениями;
- `sql/queries.sql` — SQL-запросы проекта с комментариями; каждый
  запрос помечен строкой `-- name: <имя>`;
- `db/database.py` — функция `get_connection()`: подключение к
  `data/certhub.sqlite` и включение `PRAGMA foreign_keys = ON`;
  функция `create_schema()` выполняет `sql/schema.sql`;
- `db/import_json.py` — перенос данных из JSON в таблицы
  (`executemany()`, параметры `?`, `commit()` / `rollback()`);
- `db/queries.py` — загрузка запросов из `sql/queries.sql` и их
  выполнение по имени: `fetch_all()` / `fetch_one()` открывают соединение,
  включают `conn.row_factory = sqlite3.Row` и передают значения
  именованными параметрами (`:today`, `:id`, ...).

SQL-запросы не собираются из строк: значения из адреса страницы
(дата, количество дней, идентификатор) всегда передаются параметрами.

## Django ORM, административная панель и формы (ПР9–ПР11)

Рабочий веб-интерфейс использует модели `Organization`, `Domain` и
`Certificate`. Между моделями настроены связи `ForeignKey` с
`on_delete=PROTECT` и осмысленными `related_name`. Миграция
`certificates.0002_import_legacy_data` переносит исходные JSON-записи в
`db.sqlite3`. Ручной SQL-слой ПР7 сохранён как учебный этап и используется
регрессионными тестами.

Повторно используемые запросы вынесены в `DomainQuerySet` и
`CertificateQuerySet`: поиск, активные, отозванные, истёкшие и требующие
продления сертификаты, определение незащищённых доменов и загрузка связанных
объектов через `select_related()`. Списки поддерживают проверяемую формами
фильтрацию, безопасную сортировку и пагинацию с сохранением GET-параметров.

В Django Admin зарегистрированы все три модели. Настроены столбцы, поиск,
фильтры, сортировка, постраничный вывод, inline-связи и массовые операции.
Django Debug Toolbar доступен в режиме разработки по адресу `/__debug__/`.

`CertificateForm` на основе `ModelForm` реализует выпуск и редактирование,
проверяет даты, владельца домена и пересечение сроков неотозванных
сертификатов. Отзыв выполняется только POST-запросом с CSRF-защитой.

### SQL-запросы (`sql/queries.sql`)

| № | Имя | Что возвращает | Конструкции |
|---|-----|----------------|-------------|
| 1 | `summary` | количество организаций, доменов, сертификатов, средний срок | COUNT, SUM, AVG, подзапросы |
| 2 | `domain_list` | домены с владельцем, числом сертификатов и сроком защиты | JOIN, LEFT JOIN, GROUP BY, MAX |
| 3 | `domain_detail` | один домен с владельцем | JOIN, WHERE, GROUP BY |
| 4 | `domain_certificates` | история сертификатов домена со статусом | WHERE, CASE |
| 5 | `unprotected_domains` | домены без действующего сертификата на дату | WHERE, подзапрос NOT IN, JOIN |
| 6 | `certificate_list` | все сертификаты со статусом и остатком дней | JOIN трех таблиц, CASE |
| 7 | `certificate_detail` | полная информация о сертификате | JOIN, WHERE |
| 8 | `expiring_certificates` | сертификаты, истекающие в ближайшие N дней | WHERE, BETWEEN, JOIN |
| 9 | `status_counts` | количество сертификатов в каждом статусе | COUNT, GROUP BY |
| 10 | `type_statistics` | количество и сроки по типам DV/OV/EV | COUNT, AVG, MIN, MAX, GROUP BY |
| 11 | `organization_statistics` | домены и сертификаты каждой организации | LEFT JOIN, COUNT, SUM, GROUP BY |
| 12 | `large_organizations` | организации, у которых не меньше N доменов | JOIN, GROUP BY, HAVING |

Статус сертификата на дату вычисляется в SQL выражением `CASE` по тем же
правилам, что и метод `Certificate.get_status()`; тесты проверяют, что
результаты совпадают.

### Создание базы и проверка запросов

Создать (или пересоздать) базу и перенести данные из JSON:

```
python -m db.import_json
```

Выполнить все запросы файла на текущей базе и вывести результаты:

```
python -m db.queries
```

Проверка в SQLite CLI:

```
sqlite3 data/certhub.sqlite
.parameter set :today "'2026-10-25'"
.parameter set :date "'2026-10-25'"
.parameter set :id 3
.parameter set :days 30
.parameter set :min_domains 2
.read sql/queries.sql
```

## Веб-интерфейс

| URL | Представление | Страница |
|-----|---------------|----------|
| `/` | `homepage.views.HomePageView` (TemplateView) | главная: сводка по статусам, сертификаты для продления |
| `/domains/` | `domains.views.DomainListView` (ListView) | список доменов со статусом текущего сертификата |
| `/domains/<slug:slug>/` | `domains.views.DomainDetailView` (DetailView по slug) | домен, владелец, защита на сегодня, история сертификатов |
| `/domains/<int:domain_id>/` | `domains.views.LegacyDomainRedirectView` (RedirectView) | постоянное перенаправление со старого адреса на адрес со slug |
| `/domains/unprotected/?date=` | `domains.views.unprotected_domains()` | поиск доменов без действующего сертификата на дату |
| `/certificates/` | `certificates.views.CertificateListView` (ListView) | таблица сертификатов с фильтрами и пагинацией |
| `/certificates/create/` | `certificates.views.CertificateCreateView` (CreateView) | выпуск сертификата через ModelForm |
| `/certificates/<int:certificate_id>/` | `certificates.views.CertificateDetailView` (DetailView) | сертификат: тип, домен, организация, срок, статус |
| `/certificates/<int:certificate_id>/edit/` | `certificates.views.CertificateUpdateView` (UpdateView) | редактирование сертификата |
| `/certificates/<int:certificate_id>/revoke/` | `certificates.views.certificate_revoke()` | отзыв сертификата POST-запросом |
| `/certificates/expiring/?days=` | `certificates.views.expiring_certificates()` | сертификаты, истекающие в ближайшие N дней |
| `/certificates/statistics/` | `certificates.views.statistics()` | статистика по статусам, типам и организациям |

Если домен или сертификат с указанным идентификатором не найден,
DetailView/UpdateView возвращают код 404. Для таких ответов подключен
собственный обработчик `handler404` (`homepage.views.page_not_found()`),
он показывается при `DEBUG = False`.

Путь данных страницы: база SQLite → Django ORM/QuerySet → представление →
контекст → шаблон Django. Представления не формируют HTML и SQL в Python.
Формы проверяются методом `is_valid()`, а значения используются из
`cleaned_data`.

### Классовые представления и примесь DataMixin (ПР13)

Основные страницы переведены на представления на основе классов:
`TemplateView`, `ListView`, `DetailView`, `CreateView`, `UpdateView` и
`RedirectView`. Выборка и фильтрация настраиваются в `get_queryset()`,
дополнительные данные — в `get_context_data()` и `extra_context`
(описание страницы, общее количество найденных записей с учётом фильтров).
Бизнес-проверки выпуска и редактирования по-прежнему выполняет
`CertificateForm`, сообщения об успехе выводит `SuccessMessageMixin`.

Постраничный вывод выполняет `ListView` (`paginate_by = 5`, `allow_empty`
по умолчанию `True`: при пустой выборке показывается сообщение, а не 404).
Общий шаблон `templates/includes/pagination.html` строит ссылки тегом
`{% querystring page=... %}`, поэтому фильтры и сортировка сохраняются при
переходе между страницами.

Повторяющиеся операции вынесены в примесь `certhub/utils.py::DataMixin`:
заголовок страницы (`title_page` → переменная `title`), количество записей
на странице и метод `get_mixin_context()` для динамических заголовков
(«Сертификат CH-000001», «Домен example.ru»). Базовый шаблон формирует
заголовок вкладки как «<title> – CertHub». Примесь копирует `extra_context`
в экземпляр представления, чтобы заголовок одной страницы не попадал в
общий атрибут класса и не «перетекал» на другие страницы.

## Шаблоны Django

### Базовый шаблон и наследование

`templates/base.html` — общий каркас всех страниц: HTML-документ,
Bootstrap, собственный CSS, шапка с логотипом, навигация, подвал
и подключение JavaScript. Дочерние шаблоны наследуют его
(`{% extends "base.html" %}`) и переопределяют блок `{% block content %}`.
Заголовок вкладки берётся из переменной `title` (её передаёт `DataMixin`);
страницы на функциях-представлениях переопределяют `{% block title %}`.

### Включаемые шаблоны

| Шаблон | Что отображает | Где подключается |
|--------|----------------|------------------|
| `templates/includes/navigation.html` | навигация, активный раздел подсвечивается | `base.html` |
| `templates/includes/pagination.html` | постраничная навигация с сохранением GET-параметров | списки доменов и сертификатов |
| `domains/includes/domain_card.html` | карточка домена: владелец, зона, защита | список доменов, страница домена |
| `certificates/includes/certificate_status.html` | бейдж статуса сертификата | списки и страницы доменов и сертификатов |

Параметры передаются через `with`:
`{% include "domains/includes/domain_card.html" with is_detail_page=True %}`.

### Контекст, циклы и условия

Представления передают данные контекстом: `ListView` — список текущей
страницы (`certificates`, `domains`), `page_obj`, `paginator`,
`is_paginated`; `DetailView` — объект (`certificate`, `domain`). Списки
выводятся циклом `{% for %}` с веткой `{% empty %}` для пустой коллекции.
Условия `{% if %}` выбирают цвет статуса (действует / скоро истекает /
истек / отозван / еще не действует), показывают «нет сертификата» и
«домен не защищен».

### Именованные URL и пространства имен

У каждого приложения задан `app_name`; ссылки в шаблонах строятся только
через `{% url %}`:

- `homepage:index`;
- `domains:list`, `domains:detail`;
- `domains:unprotected`;
- `certificates:list`, `certificates:detail`;
- `certificates:expiring`, `certificates:statistics`.

Навигация: Главная | Домены | Сертификаты | Статистика. Поиск незащищенных
доменов открывается со страницы доменов, список сертификатов для
продления — со страницы сертификатов.

### Фильтры шаблонов

Фильтры используются только для отображения данных:

- `|length` — количество организаций, доменов, сертификатов;
- `|default:"Без названия"` — значение по умолчанию;
- `|ru_date` (собственный) — даты ГГГГ-ММ-ДД из базы в виде ДД.ММ.ГГГГ;
- `|floatformat:0` — средний срок действия в статистике;
- `|yesno:"да,нет"` — признак отзыва сертификата;
- `|upper` — серийный номер и доменная зона.

### Статические файлы

Статика находится в `homepage/static/homepage/` и подключается в
`base.html` через `{% load static %}` и `{% static %}`:

- `css/style.css` — собственное оформление: шапка, карточки доменов,
  бейджи статусов, сводка на главной, счетчик оставшихся дней;
- `js/main.js` — текущий год в подвале и быстрый фильтр таблицы
  сертификатов;
- `img/logo.png` — логотип (щит с замком) в шапке.

## Операции веб-интерфейса

### Доступно в браузере

- просмотр доменов и статуса их текущих сертификатов;
- просмотр домена: владелец, защита на сегодня, история сертификатов;
- поиск доменов, не защищенных на выбранную дату;
- просмотр сертификатов, их сроков и статусов;
- список сертификатов, истекающих в ближайшие N дней;
- статистика: статусы, типы сертификатов, организации, крупные клиенты;
- сводка на главной странице;
- фильтрация и пагинация доменов и сертификатов;
- выпуск, редактирование и отзыв сертификатов.

### Изменение данных

Изменение сертификатов выполняется через ModelForm. Отзыв не удаляет запись,
а меняет её состояние. Организации, домены и сертификаты также доступны в
Django Admin с поиском, фильтрами и просмотром связанных объектов.

## Пользователи и разграничение доступа (ПР14)

### Пользовательская модель

Приложение `users` содержит модель `users.User`, унаследованную от
`AbstractUser` и дополненную полем `name` (имя для отображения). Модель
подключена настройкой `AUTH_USER_MODEL = 'users.User'`;
`REQUIRED_FIELDS = ['email', 'name']` используется командой
`createsuperuser`. В Django Admin модель управляется через `UserAdmin`
(дополнительные `fieldsets`/`add_fieldsets`, поиск, фильтр по группам и
inline-список сертификатов пользователя).

> При переходе на пользовательскую модель база `db.sqlite3` создаётся заново:
> `python manage.py migrate` (исходные данные переносит миграция
> `certificates.0002_import_legacy_data`), затем
> `python manage.py createsuperuser`.

### Страницы пользователя

| URL | Представление | Назначение |
|-----|---------------|------------|
| `/users/register/` | `RegisterView` (CreateView + `CustomUserCreationForm`) | регистрация: логин, имя, e-mail, пароль дважды |
| `/users/register-done/` | `RegisterDoneView` (TemplateView) | подтверждение регистрации |
| `/users/login/` | `LoginView` + `LoginForm` (наследник `AuthenticationForm`) | вход |
| `/users/logout/` | `LogoutView` (только POST с CSRF) | выход |
| `/users/profile/` | `ProfileUpdateView` (LoginRequiredMixin + UpdateView) | имя и e-mail текущего пользователя; логин не редактируется |
| `/users/password-change/` | `PasswordChangeView` | смена пароля |
| `/users/password-reset/` | `PasswordResetView` и связанные представления | восстановление пароля по ссылке из письма |

Формы регистрации и профиля проверяют уникальность e-mail методом
`clean_email()`: адрес используется для восстановления пароля. Пароли
проверяются валидаторами `AUTH_PASSWORD_VALIDATORS` и хранятся в виде хеша.

Письма отправляет файловый почтовый бэкенд
(`EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'`),
каждое письмо сохраняется в каталог `sent_emails/` (исключён из Git).
Ссылка восстановления содержит `uidb64` и одноразовый токен
`default_token_generator`, который перестаёт действовать после смены пароля.

### Владелец сертификата и права

У сертификата есть владелец `Certificate.owner` (ответственный сотрудник).
При выпуске через `CertificateCreateView.form_valid()` владельцем
назначается `request.user`; из формы это поле не приходит. У записей,
перенесённых из исходных JSON-файлов, владелец не назначен.

| Действие | Аноним | Пользователь | Менеджер (группа «Менеджеры сертификатов») |
|----------|--------|--------------|--------------------------------------------|
| главная, домены, статистика, «требуют продления» | да | да | да |
| список и карточка сертификатов | вход | только свои | все (`view_certificate`) |
| выпуск сертификата | вход | да, владелец — он сам | да |
| редактирование | вход | только свои | все (`change_certificate`) |
| отзыв (POST) | вход | только свои | все (`revoke_any_certificate`) |

Ограничение выполняется на сервере: `LoginRequiredMixin`/`login_required`
требуют входа, а `CertificateQuerySet.available_to(user, permission)`
ограничивает набор записей, поэтому чужой сертификат по прямому адресу
возвращает 404. Собственное разрешение `revoke_any_certificate` объявлено в
`Certificate.Meta.permissions`. Контекстный процессор
`users.context_processors.navigation_context` передаёт во все шаблоны
признак `is_manager`, навигация показывает имя пользователя, бейдж
«Менеджер», ссылки профиля, смены пароля и кнопку выхода.

## Структура проекта

```text
cert_service/
├── README.md
├── requirements.txt
├── manage.py            — управление Django-проектом
├── main.py              — консольная версия: меню и сценарии
├── storage.py           — JSON ↔ объекты (консольная версия)
├── utils.py             — безопасный ввод
├── certhub/             — пакет настроек Django-проекта
│   ├── settings.py
│   ├── urls.py          — маршруты верхнего уровня, handler404
│   ├── utils.py         — примесь DataMixin для классовых представлений
│   ├── asgi.py
│   └── wsgi.py
├── templates/           — шаблоны уровня проекта
│   ├── base.html
│   ├── registration/    — шаблоны входа, регистрации, профиля и паролей
│   └── includes/
│       ├── navigation.html
│       ├── pagination.html
│       └── form_fields.html
├── homepage/            — главная страница, обработчик 404, статика
│   ├── static/homepage/
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── img/logo.png
│   ├── templates/homepage/
│   │   ├── index.html
│   │   └── 404.html
│   ├── templatetags/
│   │   └── certhub_filters.py — фильтр |ru_date
│   ├── urls.py
│   └── views.py
├── domains/             — страницы доменов
│   ├── templates/domains/
│   │   ├── domain_list.html
│   │   ├── domain_detail.html
│   │   ├── unprotected.html
│   │   └── includes/domain_card.html
│   ├── urls.py
│   └── views.py
├── users/               — пользовательская модель, вход, регистрация, профиль
│   ├── models.py        — User(AbstractUser)
│   ├── forms.py         — LoginForm, CustomUserCreationForm, UserProfileForm
│   ├── views.py         — RegisterView, RegisterDoneView, ProfileUpdateView
│   ├── urls.py          — вход/выход, пароли, регистрация, профиль
│   ├── admin.py         — UserAdmin с inline сертификатов
│   └── context_processors.py — признак is_manager для навигации
├── certificates/        — страницы сертификатов
│   ├── templates/certificates/
│   │   ├── certificate_list.html
│   │   ├── certificate_detail.html
│   │   ├── expiring.html
│   │   ├── statistics.html
│   │   └── includes/certificate_status.html
│   ├── urls.py
│   └── views.py
├── db/                  — работа с SQLite (ПР7)
│   ├── __init__.py
│   ├── database.py      — подключение, PRAGMA foreign_keys, схема
│   ├── import_json.py   — перенос данных из JSON в SQLite
│   └── queries.py       — выполнение именованных запросов
├── sql/
│   ├── schema.sql       — создание таблиц
│   └── queries.sql      — SQL-запросы проекта
├── models/              — классы предметной области (ПР3)
│   ├── __init__.py
│   ├── base.py          — базовый класс Entity
│   ├── organizations.py — Organization и функции работы с организациями
│   ├── domains.py       — Domain и функции работы с доменами
│   ├── validity.py      — Validity (срок действия)
│   └── certificates.py  — Certificate и функции работы с сертификатами
├── data/
│   ├── organizations.json
│   ├── domains.json
│   ├── certificates.json
│   └── certhub.sqlite   — база данных SQLite
├── conftest.py          — общие фикстуры pytest-django
├── pytest.ini           — настройки pytest
├── homepage/tests/, domains/tests/, certificates/tests/, users/tests/
│                        — тесты Django-приложений (см. «Запуск тестов»)
└── tests/               — тесты консольной версии и слоя SQLite (ПР1–ПР7)
    ├── conftest.py      — временная база SQLite для тестов
    ├── test_organizations.py
    ├── test_domains.py
    ├── test_validity.py
    ├── test_certificates.py
    ├── test_storage.py
    └── test_database.py — схема, импорт, SQL-запросы
```

Функции из ПР1 сохранены: `is_valid_term()`, `get_expiry_date()` и
`get_days_left()` перешли в методы класса `Validity`,
`get_certificate_status()` осталась функцией модуля `models/certificates.py`.

Отдельное Django-приложение для организаций не создавалось: организация
отображается на страницах доменов и сертификатов. Пользователи системы —
сотрудники, выпускающие сертификаты (приложение `users`).

## Требования

- Python 3.11+;
- Django 5.2;
- Django Debug Toolbar 6;
- pytest и pytest-django;
- flake8.

Установка зависимостей:

```
pip install -r requirements.txt
```

## Запуск

Веб-версия (миграции создают структуру ORM и переносят исходные JSON-данные):

```
python manage.py migrate
python manage.py runserver
```

После запуска открыть http://127.0.0.1:8000/

Консольная версия (сохранена):

```
python main.py
```

## Запуск тестов (ПР15)

Автоматизированные тесты используют **pytest** и плагин **pytest-django**.
Настройки находятся в `pytest.ini`:

```ini
[pytest]
DJANGO_SETTINGS_MODULE = certhub.settings
python_files = test_*.py
testpaths = .
pythonpath = .
addopts = -v
norecursedirs = venv .venv .git __pycache__ docs tmp data sql templates media sent_emails
```

Тесты Django-приложения лежат в каталогах `tests/` каждого приложения,
общие фикстуры — в корневом `conftest.py`:

| Каталог | Файлы | Что проверяется |
|---------|-------|-----------------|
| `homepage/tests/` | `test_views.py` | главная страница, базовый шаблон, навигация, handler404, примесь `DataMixin` |
| `domains/tests/` | `test_models.py`, `test_forms.py`, `test_views.py`, `test_urls.py` | slug, `DomainQuerySet`, фильтры, карточка по slug, перенаправление, поиск незащищённых доменов |
| `certificates/tests/` | `test_models.py`, `test_managers.py`, `test_forms.py`, `test_views.py`, `test_urls.py`, `test_access.py` | статусы и ограничения модели, методы `CertificateQuerySet`, бизнес-правила `CertificateForm`, CBV и пагинация, разграничение доступа |
| `users/tests/` | `test_models.py`, `test_forms.py`, `test_views.py`, `test_urls.py` | пользовательская модель и хеширование паролей, регистрация, вход/выход, профиль, смена и восстановление пароля |
| `tests/` | `test_*.py` | консольная версия и слой SQLite ПР1–ПР7 (временная копия базы) |

Фикстуры `conftest.py`: `user`, `another_user`, `manager` (группа
«Менеджеры сертификатов»), `organization`, `domain`, `another_domain`,
`certificate`, `revoked_certificate`, `expired_certificate`,
`another_certificate`, `certificate_factory`, `certificate_data`,
`authenticated_client`, `another_client`, `manager_client`, `password`.
pytest-django создаёт отдельную тестовую базу данных (в неё также
переносятся исходные данные миграцией `0002`), поэтому рабочая
`db.sqlite3` при запуске тестов не используется и не изменяется. Для
ускорения тестов автоматическая фикстура подключает быстрый хешер паролей.

Основные команды:

```
pytest                                   # весь набор (подробный вывод из addopts)
pytest --collect-only -q                 # какие тесты обнаружены
pytest users/tests/                      # тесты одного приложения
pytest certificates/tests/test_forms.py  # один модуль
pytest certificates/tests/test_access.py::test_cannot_revoke_another_users_certificate
pytest -k "another_users"                # отбор по имени
pytest --lf                              # повторить упавшие в прошлый раз
pytest -x --tb=short                     # остановиться на первой ошибке
```

## Проверка качества кода

```
flake8 .
```

Перед защитой также полезно выполнить `python manage.py check` и
`python manage.py findstatic homepage/img/logo.png`.

## План развития

- разработка API;
- контейнеризация приложения;
- настройка CI/CD.
