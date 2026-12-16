from faker import Faker
from sqlalchemy import exists, select
from sqlalchemy.orm import Session
import random
import os
import hashlib
from datetime import date, timedelta
from itertools import product

from zpi_day.db.engine import get_engine
from zpi_day.db.models import *

fake = Faker("pl_PL")

STUDENTS_PER_EDITION = 120
TEAM_SIZE = 4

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


def create_stages(session: Session, editions: list[Edycja]) -> list[Etap]:
    stages = [
        Etap(
            edycja_id = edition.id,
            nazwa = name,
            termin_oddania = semester_start(edition.rok) + timedelta(weeks = week - 1, days = 4),
            rodzaj = kind
        ) for edition in editions
        for name, week, kind in (
            ('Fiszka', 2, RodzajEtapu.WEWNETRZNY),
            ('Raport techniczny', 10 // 2, RodzajEtapu.WEWNETRZNY),
            ('Plakat projektowy', 8, RodzajEtapu.ZEWNETRZNY),
            ('Prezentacja', 9, RodzajEtapu.ZEWNETRZNY),
            ('Wystąpienie', 10, RodzajEtapu.ZEWNETRZNY),
        )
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


def seed(session: Session) -> None:
    # TODO: wstawiaj dane w kolejności kluczy obcych:
    # osoby/edycje -> etapy/projekty -> realizacje_etapow -> ...
    admins = create_admins(session)
    students = create_students(session)
    workers = create_workers(session)
    editions = create_editions(session)
    session.flush()  # osoby i edycje dostają id

    stages = create_stages(session, editions)
    projects = create_projects(session, editions, workers)
    session.flush()  # etapy i projekty dostają id
    
    project_students = create_project_students(session, projects, students)
    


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
