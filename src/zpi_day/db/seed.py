from faker import Faker
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import exists, select
from sqlalchemy.orm import Session
import random
import os
import hashlib
import textwrap
from datetime import date, datetime, timedelta
from itertools import product
from pathlib import Path
from zoneinfo import ZoneInfo

from zpi_day.db.engine import get_engine
from zpi_day.db.models import *

fake = Faker("pl_PL")

STUDENTS_PER_EDITION = 120
TEAM_SIZE = 4
CURRENT_DATE = date(2026, 12, 1)
TIMEZONE = ZoneInfo('Europe/Warsaw')
GRADING_TIME = timedelta(days = 7)
GRADE_WEIGHTS = (1, 3, 4, 5, 4, 3)
STORAGE_DIR = Path(os.getenv('STORAGE_DIR', 'storage'))
FONTS_DIR = Path(__file__).parent / 'fonts'

def draw_name_surname() -> tuple[str, str]:
    if random.random() < 0.5:
        return fake.first_name_male(), fake.last_name_male()
    return fake.first_name_female(), fake.last_name_female()


def hash_password(password: str) -> str:
    sol = os.urandom(16)
    hash = hashlib.pbkdf2_hmac("sha256", password.encode(), sol, 600_000)
    return f"pbkdf2_sha256$600000${sol.hex()}${hash.hex()}"


def create_admins(session: Session) -> list[Administrator]:
    admins = [Administrator(login = "admin", haslo = hash_password("admin"))]
    for _ in range(2):
        admins.append(
            Administrator(
                login = fake.unique.user_name(),
                haslo = hash_password(fake.password(length=12))
            )
        )
    session.add_all(admins)
    return admins


def create_students(session: Session) -> list[Osoba]:
    students = [
        Osoba(
            typ = TypOsoby.STUDENT,
            id_usos = fake.unique.numerify('######'),
            imie = name,
            nazwisko = surname,
            email = f'{nr_index}@student.pwr.edu.pl',
            tytul_naukowy = None,
            nr_indeksu = nr_index
        ) for (name, surname), nr_index in (
            (draw_name_surname(), fake.unique.numerify('######')) for _ in range(360)
        )
    ]
    session.add_all(students)
    return students


def create_workers(session: Session) -> list[Osoba]:
    workers = [
        Osoba(
            typ = TypOsoby.PRACOWNIK,
            id_usos = fake.unique.numerify('######'),
            imie = name,
            nazwisko = surname,
            email = f'{name}.{surname}@pwr.edu.pl',
            tytul_naukowy = fake.enum(Tytul),
            nr_indeksu = None
        ) for name, surname in (draw_name_surname() for _ in range(30))
    ]
    session.add_all(workers)
    return workers


def create_editions(session: Session) -> list[Edycja]:
    years = range(2024, 2027)
    current_year = max(years)
    editions = [
        Edycja(
            rok = year,
            status = Status.W_TRAKCIE if year == current_year else Status.ZAKONCZONE,
            termin_zgloszen = fake.date_between(date(year, 1, 5), date(year, 1, 20))
        ) for year in years
    ]
    session.add_all(editions)
    return editions


def semester_start(year: int) -> date:
    oct1 = date(year, 10, 1)
    return oct1 + timedelta(days = (7 - oct1.weekday()) % 7)


STAGES = (
    ('Fiszka', 2, RodzajEtapu.WEWNETRZNY),
    ('Raport techniczny', 10 // 2, RodzajEtapu.WEWNETRZNY),
    ('Plakat projektowy', 8, RodzajEtapu.ZEWNETRZNY),
    ('Prezentacja', 9, RodzajEtapu.ZEWNETRZNY),
    ('Wystąpienie', 10, RodzajEtapu.ZEWNETRZNY),
)


def create_stages(session: Session, editions: list[Edycja]) -> list[Etap]:
    stages = [
        Etap(
            edycja_id = edition.id,
            nazwa = name,
            termin_oddania = semester_start(edition.rok) + timedelta(weeks = week - 1, days = 4),
            rodzaj = kind
        ) for edition in editions
        for name, week, kind in STAGES
    ]
    session.add_all(stages)
    return stages


PROJECT_TYPES = (
    'Aplikacja mobilna do', 'System webowy do', 'Platforma do',
    'Narzędzie do', 'Serwis internetowy do', 'Asystent AI do',
)
PROJECT_TOPICS = (
    'rezerwacji sal wykładowych', 'zarządzania wolontariatem', 'monitorowania jakości powietrza',
    'planowania podróży', 'nauki języków obcych', 'zarządzania budżetem domowym',
    'organizacji wydarzeń studenckich', 'wymiany książek', 'analizy danych sportowych',
    'zarządzania flotą rowerów miejskich', 'wsparcia osób starszych', 'zamawiania posiłków w stołówce',
    'śledzenia nawyków', 'wyszukiwania praktyk studenckich', 'zarządzania projektami zespołowymi',
)
PROJECT_GOALS = (
    'Celem projektu jest stworzenie rozwiązania, które {}.',
    'Projekt ma na celu przygotowanie systemu, który {}.',
    'Zespół zbuduje działający prototyp, który {}.',
)
PROJECT_BENEFITS = (
    'ułatwi codzienną pracę użytkownikom', 'skróci czas obsługi zgłoszeń',
    'zautomatyzuje ręcznie wykonywane czynności', 'pozwoli lepiej analizować zebrane dane',
    'poprawi komunikację między uczestnikami', 'zmniejszy liczbę błędów w procesie',
)


def create_projects(session: Session, editions: list[Edycja], workers: list[Osoba]) -> list[Projekt]:
    projects = [
        Projekt(
            edycja_id = edition.id,
            opiekun_id = random.choice(workers).id,
            nazwa = f'{kind} {topic}',
            cel = random.choice(PROJECT_GOALS).format(random.choice(PROJECT_BENEFITS)),
            status = Status.ZAKONCZONE if edition.status == Status.ZAKONCZONE else Status.W_TRAKCIE
        ) for edition in editions
        for kind, topic in random.sample(
            list(product(PROJECT_TYPES, PROJECT_TOPICS)),
            k = STUDENTS_PER_EDITION // TEAM_SIZE + random.randint(-1, 1)
        )
    ]
    session.add_all(projects)
    return projects


def create_project_students(session: Session, projects: list[Projekt], students: list[Osoba]) -> list[ProjektStudent]:
    members = [
        ProjektStudent(
            projekt_id = projects[number % len(projects)].id,
            student_id = student.id
        ) for number, student in enumerate(random.sample(students, k = len(students)))
    ]
    session.add_all(members)
    return members


EDITION_REQUIREMENTS = (
    *(
        (f'Spełnienie wymagań etapu: {name}', f'Wszystkie wymagania etapu „{name}” zostały zrealizowane w terminie.')
        for name, *_ in STAGES
    ),
    ('Spójność projektu', 'Kolejne etapy tworzą spójną całość i realizują ten sam cel projektu.'),
    ('Ogólna jakość projektu', 'Rozwiązanie jest dopracowane, działające i dobrze udokumentowane.'),
)
STAGE_REQUIREMENTS = {
    'Fiszka': (
        ('Fiszka zawiera nazwę, cel projektu i skład zespołu', 'Wszystkie trzy elementy są obecne i aktualne.'),
        ('Cel projektu jest opisany jasno i zwięźle', 'Cel jest zrozumiały bez dodatkowych wyjaśnień.'),
        ('Fiszka jest czytelna i estetyczna', 'Tekst jest czytelny, a układ uporządkowany.'),
    ),
    'Raport techniczny': (
        ('Raport opisuje architekturę i zastosowane technologie', 'Opis jest kompletny i zgodny z rozwiązaniem.'),
        ('Raport zawiera opis testów', 'Przedstawiono sposób i wyniki testowania.'),
        ('Raport jest spójny z celem przedstawionym na fiszce', 'Treść raportu realizuje cel projektu.'),
        ('Raport jest poprawny językowo i redakcyjnie', 'Brak istotnych błędów, poprawna struktura rozdziałów.'),
    ),
    'Plakat projektowy': (
        ('Plakat przedstawia problem, rozwiązanie i efekty', 'Wszystkie trzy elementy są widoczne na plakacie.'),
        ('Plakat jest spójny z raportem technicznym', 'Informacje na plakacie są zgodne z raportem.'),
        ('Plakat jest czytelny z odległości kilku metrów', 'Odpowiednia wielkość tekstu i kontrast.'),
    ),
    'Prezentacja': (
        ('Prezentacja przedstawia cel, rozwiązanie i wyniki', 'Każdy z elementów ma osobny slajd.'),
        ('Prezentacja jest spójna z plakatem i raportem', 'Treść prezentacji jest zgodna z poprzednimi etapami.'),
        ('Slajdy są czytelne i nieprzeładowane treścią', 'Na slajdzie znajduje się najwyżej kilka punktów.'),
    ),
    'Wystąpienie': (
        ('Wystąpienie mieści się w wyznaczonym czasie', 'Wystąpienie nie przekracza 10 minut.'),
        ('Zespół prezentuje działające rozwiązanie', 'Wystąpienie zawiera demonstrację działania.'),
        ('Wystąpienie jest spójne z prezentacją', 'Omawiane treści są zgodne ze slajdami.'),
        ('Zespół trafnie odpowiada na pytania', 'Odpowiedzi są rzeczowe i poprawne.'),
    ),
}
STAGE_FILES = {
    'Fiszka': (FormatPliku.PNG, (1200, 800)),
    'Raport techniczny': (FormatPliku.PDF, (840, 1188)),
    'Plakat projektowy': (FormatPliku.PNG, (840, 1188)),
    'Prezentacja': (FormatPliku.PDF, (1280, 720)),
}
STUDENT_COMMENTS = (
    'Wrzucamy aktualną wersję do przejrzenia.', 'Poprawiliśmy uwagi z poprzedniej wersji.',
    'Czy możemy prosić o opinię przed terminem?', 'Dodaliśmy brakujące elementy.',
)
STAFF_COMMENTS = (
    'Proszę doprecyzować cel projektu.', 'Wygląda dobrze, proszę o drobne poprawki redakcyjne.',
    'Brakuje odniesienia do wymagań etapu.', 'Proszę zadbać o spójność z poprzednimi etapami.',
    'Dobra robota, tak trzymać.',
)


def moment(start: date, end: date) -> datetime:
    return fake.date_time_between(start, end, tzinfo = TIMEZONE)


def stage_start(stage: Etap, stages: dict[int, Etap]) -> date:
    return max(
        (s.termin_oddania for s in stages.values()
         if s.edycja_id == stage.edycja_id and s.termin_oddania < stage.termin_oddania),
        default = semester_start(stage.termin_oddania.year)
    )


def stage_status(stage: Etap) -> StatusEtapu:
    if stage.termin_oddania > CURRENT_DATE:
        return StatusEtapu.W_TRAKCIE
    if stage.termin_oddania + GRADING_TIME > CURRENT_DATE:
        return StatusEtapu.ODDANY
    return StatusEtapu.OCENIONY


def draw_grade(requirements: list[WymaganiaEtapu] | list[WymaganiaEdycji]) -> tuple[Ocena, str]:
    value = random.choices(list(Ocena), GRADE_WEIGHTS)[0]
    unmet = random.sample(requirements, k = round((5 - float(value.value)) * len(requirements) / 3))
    if not unmet:
        return value, 'Wszystkie wymagania zostały spełnione.'
    return value, 'Niespełnione wymagania: ' + '; '.join(r.opis for r in unmet) + '.'


def create_edition_requirements(session: Session, editions: list[Edycja]) -> dict[int, list[WymaganiaEdycji]]:
    requirements = {
        edition.id: [
            WymaganiaEdycji(edycja_id = edition.id, opis = description, kryteria_oceniania = criteria)
            for description, criteria in EDITION_REQUIREMENTS
        ] for edition in editions
    }
    session.add_all(r for group in requirements.values() for r in group)
    return requirements


def create_stage_requirements(session: Session, stages: list[Etap]) -> dict[int, list[WymaganiaEtapu]]:
    requirements = {
        stage.id: [
            WymaganiaEtapu(etap_id = stage.id, opis = description, kryteria_oceniania = criteria)
            for description, criteria in STAGE_REQUIREMENTS[stage.nazwa]
        ] for stage in stages
    }
    session.add_all(r for group in requirements.values() for r in group)
    return requirements


def create_declarations(session: Session, editions: list[Edycja], workers: list[Osoba]) -> list[DeklaracjaDostepnosci]:
    declarations = [
        DeklaracjaDostepnosci(
            pracownik_id = worker.id,
            edycja_id = edition.id,
            liczba_projektow_jako_recenzent = random.randint(2, 5),
            liczba_projektow_jako_przewodniczacy = random.randint(1, 3),
            data_zlozenia = fake.date_between(edition.termin_zgloszen, date(edition.rok, 6, 30))
        ) for edition in editions for worker in workers
    ]
    session.add_all(declarations)
    return declarations


def pick(capacity: dict[tuple[int, int], int], edition_id: int, excluded: set[int]) -> int:
    worker_id = random.choice([
        worker_id for (edition, worker_id), left in capacity.items()
        if edition == edition_id and left > 0 and worker_id not in excluded
    ])
    capacity[edition_id, worker_id] -= 1
    excluded.add(worker_id)
    return worker_id


def create_committees(
    session: Session, projects: list[Projekt], editions: list[Edycja], declarations: list[DeklaracjaDostepnosci]
) -> dict[Komisja, list[int]]:
    years = {edition.id: edition.rok for edition in editions}
    chairs = {(d.edycja_id, d.pracownik_id): d.liczba_projektow_jako_przewodniczacy for d in declarations}
    reviewers = {(d.edycja_id, d.pracownik_id): d.liczba_projektow_jako_recenzent for d in declarations}
    committees = {}
    for project in projects:
        excluded = {project.opiekun_id}
        year = years[project.edycja_id]
        committee = Komisja(
            projekt_id = project.id,
            przewodniczacy_id = pick(chairs, project.edycja_id, excluded),
            data_powolania = fake.date_between(date(year, 9, 1), semester_start(year))
        )
        committees[committee] = [pick(reviewers, project.edycja_id, excluded) for _ in range(2)]
    session.add_all(committees)
    return committees


def create_committee_reviewers(session: Session, committees: dict[Komisja, list[int]]) -> list[KomisjaRecenzent]:
    members = [
        KomisjaRecenzent(komisja_id = committee.id, pracownik_id = worker_id)
        for committee, worker_ids in committees.items() for worker_id in worker_ids
    ]
    session.add_all(members)
    return members


def create_realizations(session: Session, projects: list[Projekt], stages: list[Etap]) -> list[RealizacjaEtapu]:
    realizations = [
        RealizacjaEtapu(projekt_id = project.id, etap_id = stage.id, status = stage_status(stage))
        for project in projects for stage in stages if stage.edycja_id == project.edycja_id
    ]
    session.add_all(realizations)
    return realizations


def create_threads(session: Session, realizations: list[RealizacjaEtapu]) -> list[Watek]:
    threads = [Watek(realizacja_etapu_id = realization.id) for realization in realizations]
    session.add_all(threads)
    return threads


def create_entries(
    session: Session, realizations: list[RealizacjaEtapu], threads: list[Watek],
    stages: dict[int, Etap], teams: dict[int, list[int]], staff: dict[int, list[int]]
) -> list[tuple[Wpis, Komentarz | WersjaPracy, RealizacjaEtapu]]:
    entries = []
    for realization, thread in zip(realizations, threads):
        stage = stages[realization.etap_id]
        start, end = stage_start(stage, stages), min(stage.termin_oddania, CURRENT_DATE)
        if start >= end:
            continue
        students = teams[realization.projekt_id]
        versions = random.randint(0 if realization.status == StatusEtapu.W_TRAKCIE else 1, 3)
        kinds = [True] * versions + [False] * random.randint(1, 4)
        random.shuffle(kinds)
        number = 0
        for is_version, when in zip(kinds, sorted(moment(start, end) for _ in kinds)):
            author = random.choice(students if is_version else students + staff[realization.projekt_id])
            if is_version:
                number += 1
                content = WersjaPracy(numer = number)
            else:
                content = Komentarz(tresc = random.choice(STUDENT_COMMENTS if author in students else STAFF_COMMENTS))
            entries.append((Wpis(watek_id = thread.id, autor_id = author, data = when), content, realization))
    session.add_all(entry for entry, _, _ in entries)
    return entries


def create_entry_contents(
    session: Session, entries: list[tuple[Wpis, Komentarz | WersjaPracy, RealizacjaEtapu]]
) -> list[tuple[WersjaPracy, RealizacjaEtapu]]:
    for entry, content, _ in entries:
        content.wpis_id = entry.id
    session.add_all(content for _, content, _ in entries)
    return [(content, realization) for _, content, realization in entries if isinstance(content, WersjaPracy)]


def create_partial_grades(
    session: Session, realizations: list[RealizacjaEtapu], stages: dict[int, Etap],
    reviewers: dict[int, list[int]], requirements: dict[int, list[WymaganiaEtapu]]
) -> list[tuple[OcenaCzastkowa, list[WymaganiaEtapu]]]:
    grades = []
    for realization in realizations:
        if realization.status != StatusEtapu.OCENIONY:
            continue
        deadline = stages[realization.etap_id].termin_oddania
        value, comment = draw_grade(requirements[realization.etap_id])
        grade = OcenaCzastkowa(
            realizacja_etapu_id = realization.id,
            recenzent_id = random.choice(reviewers[realization.projekt_id]),
            wartosc = value,
            komentarz = comment,
            data_wystawienia = moment(deadline + timedelta(days = 1), deadline + GRADING_TIME)
        )
        grades.append((grade, requirements[realization.etap_id]))
    session.add_all(grade for grade, _ in grades)
    return grades


def create_final_grades(
    session: Session, committees: dict[Komisja, list[int]], projects: dict[int, Projekt],
    stages: dict[int, Etap], requirements: dict[int, list[WymaganiaEdycji]]
) -> list[tuple[OcenaKoncowa, list[WymaganiaEdycji]]]:
    grades = []
    for committee in committees:
        project = projects[committee.projekt_id]
        if project.status != Status.ZAKONCZONE:
            continue
        last_deadline = max(s.termin_oddania for s in stages.values() if s.edycja_id == project.edycja_id)
        value, comment = draw_grade(requirements[project.edycja_id])
        grade = OcenaKoncowa(
            projekt_id = project.id,
            wystawiajacy_id = committee.przewodniczacy_id,
            wartosc = value,
            komentarz = comment,
            data_wystawienia = moment(last_deadline + GRADING_TIME, last_deadline + 3 * GRADING_TIME)
        )
        grades.append((grade, requirements[project.edycja_id]))
    session.add_all(grade for grade, _ in grades)
    return grades


def create_grade_requirements(
    session: Session,
    partial_grades: list[tuple[OcenaCzastkowa, list[WymaganiaEtapu]]],
    final_grades: list[tuple[OcenaKoncowa, list[WymaganiaEdycji]]]
) -> None:
    session.add_all([
        *(OcenaCzastkowaWymaganiaEtapu(ocena_czastkowa_id = grade.id, wymagania_etapu_id = r.id)
          for grade, requirements in partial_grades for r in requirements),
        *(OcenaKoncowaWymaganiaEdycji(ocena_koncowa_id = grade.id, wymagania_edycji_id = r.id)
          for grade, requirements in final_grades for r in requirements),
    ])


def document_pages(stage: Etap, project: Projekt, team: list[str], number: int) -> list[list[str]]:
    title = [project.nazwa, f'{stage.nazwa}, wersja {number}', project.cel]
    if stage.nazwa == 'Raport techniczny':
        return [title, *([heading, *fake.paragraphs(3)] for heading in ('Wprowadzenie', 'Architektura', 'Testy'))]
    if stage.nazwa == 'Prezentacja':
        return [title, ['Zespół', *team], ['Korzyści', *random.sample(PROJECT_BENEFITS, 3)], ['Dziękujemy za uwagę']]
    return [title + ['Zespół:', *team]]


def render(pages: list[list[str]], size: tuple[int, int], path: Path) -> None:
    width, height = size
    title_font = ImageFont.truetype(FONTS_DIR / 'DejaVuSans-Bold.ttf', width // 30)
    text_font = ImageFont.truetype(FONTS_DIR / 'DejaVuSans.ttf', width // 50)
    accent = fake.hex_color()
    images = []
    for title, *lines in pages:
        image = Image.new('RGB', size, 'white')
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, width, height // 20), fill = accent)
        y = height // 10
        for text, font in [(title, title_font), *((line, text_font) for line in lines)]:
            for part in textwrap.wrap(text, width * 3 // (2 * font.size)):
                draw.text((width // 20, y), part, fill = 'black', font = font)
                y += font.size * 3 // 2
            y += font.size // 2
        images.append(image)
    path.parent.mkdir(parents = True, exist_ok = True)
    images[0].save(path, save_all = len(images) > 1, append_images = images[1:])


def create_attachments(
    session: Session, versions: list[tuple[WersjaPracy, RealizacjaEtapu]], stages: dict[int, Etap],
    projects: dict[int, Projekt], teams: dict[int, list[int]], names: dict[int, str]
) -> list[Plik | Odnosnik]:
    attachments = []
    for version, realization in versions:
        stage, project = stages[realization.etap_id], projects[realization.projekt_id]
        if stage.nazwa not in STAGE_FILES:
            attachments.append(Odnosnik(
                wersja_pracy_id = version.wpis_id,
                adres = f'https://www.youtube.com/watch?v={fake.pystr(11, 11)}'
            ))
            continue
        file_format, size = STAGE_FILES[stage.nazwa]
        extension = file_format.value.lower()
        path = Path('projekty', str(project.id), f'{version.wpis_id}.{extension}')
        team = [names[student_id] for student_id in teams[project.id]]
        render(document_pages(stage, project, team, version.numer), size, STORAGE_DIR / path)
        attachments.append(Plik(
            wersja_pracy_id = version.wpis_id,
            nazwa = f'{stage.nazwa} v{version.numer}.{extension}',
            sciezka = path.as_posix(),
            format = file_format,
            rozmiar_bajtow = (STORAGE_DIR / path).stat().st_size
        ))
    session.add_all(attachments)
    return attachments


def seed(session: Session) -> None:
    admins = create_admins(session)
    students = create_students(session)
    workers = create_workers(session)
    editions = create_editions(session)
    session.flush()  # osoby i edycje dostają id

    stages = create_stages(session, editions)
    projects = create_projects(session, editions, workers)
    declarations = create_declarations(session, editions, workers)
    edition_requirements = create_edition_requirements(session, editions)
    session.flush()  # etapy i projekty dostają id

    project_students = create_project_students(session, projects, students)
    stage_requirements = create_stage_requirements(session, stages)
    realizations = create_realizations(session, projects, stages)
    committees = create_committees(session, projects, editions, declarations)
    session.flush()

    stages_by_id = {stage.id: stage for stage in stages}
    projects_by_id = {project.id: project for project in projects}
    teams = {project.id: [m.student_id for m in project_students if m.projekt_id == project.id] for project in projects}
    reviewers = {committee.projekt_id: worker_ids for committee, worker_ids in committees.items()}
    staff = {
        committee.projekt_id: [projects_by_id[committee.projekt_id].opiekun_id, committee.przewodniczacy_id, *worker_ids]
        for committee, worker_ids in committees.items()
    }

    create_committee_reviewers(session, committees)
    threads = create_threads(session, realizations)
    partial_grades = create_partial_grades(session, realizations, stages_by_id, reviewers, stage_requirements)
    final_grades = create_final_grades(session, committees, projects_by_id, stages_by_id, edition_requirements)
    session.flush()

    create_grade_requirements(session, partial_grades, final_grades)
    entries = create_entries(session, realizations, threads, stages_by_id, teams, staff)
    session.flush()

    versions = create_entry_contents(session, entries)
    session.flush()

    names = {student.id: f'{student.imie} {student.nazwisko}' for student in students}
    create_attachments(session, versions, stages_by_id, projects_by_id, teams, names)


def main() -> None:
    engine = get_engine()
    try:
        with Session(engine) as session, session.begin():
            if session.scalar(select(exists().select_from(Edycja))):
                print("Dane już istnieją, pomijam generowanie.")
                return
            Faker.seed(42)
            random.seed(42)
            seed(session)
        print("Generowanie danych zakończone")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
