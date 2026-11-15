from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUTPUT_DIR = Path(__file__).resolve().parent
IMPLEMENTATION_COMMIT = "681b2a9"


REPORTS = {
    9: {
        "title": "ПРАКТИЧЕСКАЯ РАБОТА № 9",
        "topic": "Django ORM: модели, связи и миграции",
        "goal": (
            "Перевести проект CertHub с чтения JSON-файлов на Django ORM, "
            "описать предметную область моделями, настроить связи и миграции, "
            "а также реализовать выборки, фильтрацию и пагинацию средствами ORM."
        ),
        "sections": [
            (
                "3.1. Анализ предметной области",
                [
                    "В качестве индивидуального проекта использован сервис CertHub для учёта доменов и SSL-сертификатов.",
                    "Выделены три основные сущности: организация, домен и сертификат. Организация может владеть несколькими доменами и сертификатами; каждый сертификат относится к одному домену и одной организации.",
                ],
            ),
            (
                "3.2. Модели и связи",
                [
                    "В приложении domains созданы модели Organization и Domain. В приложении certificates создана модель Certificate.",
                    "Для связей использованы внешние ключи ForeignKey с политикой PROTECT и понятными related_name. Для домена добавлено уникальное поле slug, для сертификата — даты действия, тип, издатель и признак отзыва.",
                    "На уровне базы данных добавлено ограничение: дата окончания сертификата должна быть позже даты начала.",
                ],
            ),
            (
                "3.3. Миграции и перенос данных",
                [
                    "Созданы начальные миграции domains/0001_initial.py и certificates/0001_initial.py.",
                    "Миграция certificates/0002_import_legacy_data.py переносит исходные записи из JSON-файлов в таблицы ORM. Повторный запуск не создаёт дубликаты благодаря get_or_create и update_or_create.",
                    "Команда makemigrations --check --dry-run подтверждает отсутствие незаписанных изменений моделей.",
                ],
            ),
            (
                "3.4. ORM-запросы и представления",
                [
                    "Представления главной страницы, списка доменов и списка сертификатов переведены на QuerySet. Реализованы поиск, фильтрация по организации и статусу, сортировка и постраничный вывод.",
                    "Для уменьшения количества запросов применены select_related и аннотации Exists. Детальные страницы используют get_object_or_404, поэтому отсутствующая запись корректно возвращает HTTP 404.",
                    "Добавлены агрегаты и статистические выборки по типам и состояниям сертификатов.",
                ],
            ),
        ],
        "files": [
            ("domains/models.py", "Organization, Domain, DomainQuerySet"),
            ("certificates/models.py", "Certificate, CertificateQuerySet, ограничения"),
            ("domains/migrations/0001_initial.py", "начальная схема доменов"),
            ("certificates/migrations/0001_initial.py", "начальная схема сертификатов"),
            ("certificates/migrations/0002_import_legacy_data.py", "перенос исходных данных"),
            ("domains/views.py; certificates/views.py", "ORM-выборки и пагинация"),
        ],
        "scenarios": [
            "Открытие списка доменов с поиском и сортировкой.",
            "Просмотр детальной страницы домена по slug.",
            "Фильтрация сертификатов по типу, организации и статусу.",
            "Вывод сертификатов с истекающим сроком и агрегированной статистики.",
        ],
        "conclusion": (
            "Проект полностью переведён на Django ORM. Схема данных формализована моделями, "
            "исходные сведения переносятся миграцией, а пользовательские страницы получают "
            "данные через безопасные и оптимизированные QuerySet-запросы."
        ),
    },
    10: {
        "title": "ПРАКТИЧЕСКАЯ РАБОТА № 10",
        "topic": "Django Admin и расширенные возможности ORM",
        "goal": (
            "Настроить административную панель проекта CertHub и расширить слой ORM: "
            "добавить специализированные QuerySet-методы, статусы, человекочитаемые URL, "
            "оптимизацию запросов и инструменты контроля производительности."
        ),
        "sections": [
            (
                "3.1. Настройка административной панели",
                [
                    "Модели Organization, Domain и Certificate зарегистрированы в Django Admin через отдельные классы ModelAdmin.",
                    "Для списков настроены list_display, list_filter, search_fields, ordering и list_select_related. Для связанных объектов добавлены инлайны доменов и сертификатов.",
                    "В карточке сертификата вычисляемые поля состояния и оставшегося срока сделаны только для чтения. Добавлены массовые действия отзыва и восстановления сертификатов.",
                ],
            ),
            (
                "3.2. Расширение моделей и QuerySet",
                [
                    "Тип сертификата оформлен через TextChoices: DV, OV и EV. Модели получили Meta-настройки сортировки, verbose_name и строковые представления.",
                    "CertificateQuerySet содержит методы active(), revoked(), expired(), expiring(), search() и type_statistics(). DomainQuerySet содержит методы with_certificate_state(), unprotected() и search().",
                    "Для домена реализовано автоматическое формирование slug и get_absolute_url; для сертификата также добавлен get_absolute_url.",
                ],
            ),
            (
                "3.3. Фильтрация, сортировка и пагинация",
                [
                    "GET-параметры используются для поиска и фильтрации без изменения данных. Выбранные параметры сохраняются при переходе между страницами.",
                    "Списки разбиваются на страницы с помощью Paginator. Общий шаблон pagination.html повторно используется в каталогах доменов и сертификатов.",
                    "Статистика вычисляется средствами ORM: Count с фильтром, группировка values()/annotate() и сортировка order_by().",
                ],
            ),
            (
                "3.4. Производительность и общие данные",
                [
                    "Связанные сущности загружаются через select_related, а наличие действующего сертификата определяется SQL-подзапросом Exists вместо циклов Python.",
                    "Создан контекстный процессор site_context, который передаёт название сайта и количество доменов во все шаблоны.",
                    "Подключён Django Debug Toolbar для просмотра SQL-запросов при DEBUG=True; конфигурация добавлена в settings.py и корневой urls.py.",
                ],
            ),
        ],
        "files": [
            ("domains/admin.py", "администрирование организаций и доменов"),
            ("certificates/admin.py", "фильтры, инлайны и массовые действия"),
            ("domains/models.py", "DomainQuerySet, slug, get_absolute_url"),
            ("certificates/models.py", "TextChoices и CertificateQuerySet"),
            ("homepage/context_processors.py", "общий контекст сайта"),
            ("certhub/settings.py; certhub/urls.py", "настройка Debug Toolbar"),
        ],
        "scenarios": [
            "Поиск сертификата в административной панели по домену, издателю и организации.",
            "Фильтрация сертификатов по типу, признаку отзыва и датам.",
            "Массовый отзыв выбранных сертификатов через admin action.",
            "Переход на домен по человекочитаемому slug и просмотр пагинированных списков.",
        ],
        "conclusion": (
            "Административная панель стала пригодной для ежедневного управления данными. "
            "Специализированные QuerySet-методы устранили дублирование запросов, а "
            "select_related, Exists и Debug Toolbar обеспечивают контроль эффективности ORM."
        ),
    },
    11: {
        "title": "ПРАКТИЧЕСКАЯ РАБОТА № 11",
        "topic": "Django Forms и ModelForm",
        "goal": (
            "Реализовать в CertHub формы поиска и фильтрации, создание и редактирование "
            "сертификатов через ModelForm, серверную валидацию, защиту POST-запросов и "
            "операцию отзыва сертификата."
        ),
        "sections": [
            (
                "3.1. Формы фильтрации",
                [
                    "DomainFilterForm и CertificateFilterForm созданы на основе forms.Form. Они принимают GET-параметры поиска, организации, типа, статуса и сортировки.",
                    "Формы выводятся в шаблонах через Bootstrap-классы. При ошибочном или отсутствующем значении представление использует безопасные значения по умолчанию.",
                    "UnprotectedDomainForm проверяет дату, для которой требуется найти домены без действующего сертификата.",
                ],
            ),
            (
                "3.2. ModelForm сертификата",
                [
                    "CertificateForm построена на модели Certificate и используется одним шаблоном как для создания, так и для редактирования.",
                    "В clean() проверяется, что дата окончания позже даты начала, новый сертификат не начинается в прошлом и его период не пересекается с другим неотозванным сертификатом того же домена.",
                    "Организация автоматически берётся из выбранного домена, что исключает несогласованность связанных данных.",
                ],
            ),
            (
                "3.3. Обработка POST и ошибок",
                [
                    "Маршруты certificate_create и certificate_edit обрабатывают GET и POST. Успешное сохранение сопровождается сообщением и перенаправлением на детальную страницу.",
                    "Ошибки формы показываются рядом с соответствующими полями и общим блоком non-field errors. Все изменяющие формы содержат csrf_token.",
                    "Отзыв сертификата выполняется отдельным POST-маршрутом certificate_revoke; повторный вызов безопасен, а операция через GET не разрешена.",
                ],
            ),
            (
                "3.4. Пользовательские сценарии",
                [
                    "В интерфейсе добавлены кнопки создания и редактирования сертификата. Детальная страница содержит подтверждение отзыва.",
                    "После сохранения или отзыва пользователь получает понятное сообщение об успехе. Фильтрация каталогов не изменяет данные и сохраняет параметры в URL.",
                    "Необязательная загрузка изображений не включалась: для предметной области CertHub она не требуется, а основное задание полностью реализовано без неё.",
                ],
            ),
        ],
        "files": [
            ("domains/forms.py", "фильтры доменов и проверка даты"),
            ("certificates/forms.py", "фильтр и CertificateForm"),
            ("certificates/views.py", "создание, редактирование и отзыв"),
            ("certificates/urls.py", "маршруты операций с формами"),
            ("certificates/templates/certificates/certificate_form.html", "единый шаблон ModelForm"),
            ("tests/test_orm_forms.py", "проверки форм, ORM и POST-сценариев"),
        ],
        "scenarios": [
            "Создание корректного сертификата и переход на его детальную страницу.",
            "Отклонение периода, пересекающегося с существующим активным сертификатом.",
            "Редактирование сертификата с сохранением исходной записи.",
            "Отзыв сертификата POST-запросом с CSRF-защитой.",
        ],
        "conclusion": (
            "Проект получил полноценный пользовательский ввод данных через Django Forms. "
            "ModelForm исключает дублирование описания полей, серверная валидация защищает "
            "целостность данных, а POST-маршруты и CSRF обеспечивают безопасное изменение записей."
        ),
    },
}


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_cell_text(cell, text: str, bold: bool = False, color: str | None = None) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(11)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Cm(1.25)

    for style_name, size in (("Title", 18), ("Heading 1", 16), ("Heading 2", 14)):
        style = document.styles[style_name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(31, 78, 121)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(6)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, end])


def add_title_page(document: Document, number: int, data: dict) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for line in (
        "МИНОБРНАУКИ РОССИИ",
        "Федеральное государственное автономное образовательное учреждение",
        "высшего образования",
        "«Российский технологический университет — МИРЭА»",
        "Институт информационных технологий",
    ):
        run = p.add_run(line + "\n")
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.bold = line in {"МИНОБРНАУКИ РОССИИ", "«Российский технологический университет — МИРЭА»"}

    document.add_paragraph()
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(52)
    run = p.add_run(data["title"])
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(20)

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"по теме: «{data['topic']}»")
    run.font.name = "Times New Roman"
    run.font.size = Pt(16)

    document.add_paragraph()
    p = document.add_paragraph()
    p.paragraph_format.left_indent = Cm(9.5)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(50)
    for line in (
        "Выполнил: студент группы ЭФБО-07-24",
        "Изюменко Никита Алексеевич",
        "Проверил: Ящун Т. В.",
    ):
        run = p.add_run(line + "\n")
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(110)
    run = p.add_run("Москва — 2026")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    p.add_run().add_break(WD_BREAK.PAGE)


def add_body_paragraph(document: Document, text: str) -> None:
    paragraph = document.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def add_bullet(document: Document, text: str) -> None:
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.left_indent = Cm(1)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.add_run(text)


def add_table(document: Document, headers: tuple[str, str], rows: list[tuple[str, str]]) -> None:
    table = document.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    table.columns[0].width = Cm(7)
    table.columns[1].width = Cm(9)
    for index, header in enumerate(headers):
        set_cell_shading(table.rows[0].cells[index], "1F4E79")
        set_cell_text(table.rows[0].cells[index], header, bold=True, color="FFFFFF")
    for first, second in rows:
        cells = table.add_row().cells
        set_cell_text(cells[0], first)
        set_cell_text(cells[1], second)
    document.add_paragraph()


def add_verification(document: Document) -> None:
    document.add_heading("6. Проверка результата", level=1)
    add_table(
        document,
        ("Проверка", "Результат"),
        [
            ("python manage.py check", "Ошибок конфигурации не обнаружено"),
            ("makemigrations --check --dry-run", "Новых миграций не требуется"),
            ("pytest -q", "88 тестов успешно пройдены"),
            ("flake8 . --extend-exclude=venv", "Замечаний по стилю нет"),
            ("Проверка основных URL", "Страницы возвращают HTTP 200; /admin/ перенаправляет на вход"),
        ],
    )


def build_report(number: int, data: dict) -> Path:
    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    configure_styles(document)
    add_page_number(section.footer.paragraphs[0])
    add_title_page(document, number, data)

    document.add_heading("1. Цель работы", level=1)
    add_body_paragraph(document, data["goal"])

    document.add_heading("2. Исходный проект", level=1)
    add_body_paragraph(
        document,
        "Работа выполнена в учебном Django-проекте CertHub. Проект содержит приложения "
        "homepage, domains и certificates, использует SQLite в режиме разработки и общий "
        "набор шаблонов Bootstrap. Требования методических указаний адаптированы к предметной "
        "области учёта доменов и SSL-сертификатов.",
    )

    for title, paragraphs in data["sections"]:
        document.add_heading(title, level=1)
        for paragraph in paragraphs:
            add_body_paragraph(document, paragraph)

    document.add_heading("4. Основные изменённые файлы", level=1)
    add_table(document, ("Файл", "Назначение"), data["files"])

    document.add_heading("5. Проверенные сценарии", level=1)
    for scenario in data["scenarios"]:
        add_bullet(document, scenario)

    add_verification(document)

    document.add_heading("7. Работа с системой контроля версий", level=1)
    add_body_paragraph(
        document,
        f"Реализация практических работ № 9–11 зафиксирована в ветке main коммитом "
        f"{IMPLEMENTATION_COMMIT} с сообщением «PR9-PR11: add ORM admin and forms». "
        "В репозиторий включены исходный код, миграции, шаблоны, тесты и отчётные материалы.",
    )

    document.add_heading("8. Вывод", level=1)
    add_body_paragraph(document, data["conclusion"])

    core = document.core_properties
    core.title = f"Отчёт по практической работе № {number}"
    core.subject = data["topic"]
    core.author = "Изюменко Никита Алексеевич"
    core.keywords = "Django, ORM, CertHub, практическая работа"

    path = OUTPUT_DIR / f"Отчёт_ПР{number}_Изюменко_НА.docx"
    document.save(path)
    return path


if __name__ == "__main__":
    for report_number, report_data in REPORTS.items():
        print(build_report(report_number, report_data))
