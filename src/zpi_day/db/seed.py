from faker import Faker
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from zpi_day.db.engine import get_engine
from zpi_day.db.models import Edycja

fake = Faker("pl_PL")


def seed(session: Session) -> None:
    # TODO: wstawiaj dane w kolejności kluczy obcych:
    # osoby/edycje -> etapy/projekty -> realizacje_etapow -> ...
    pass


def main() -> None:
    engine = get_engine()
    try:
        with Session(engine) as session, session.begin():
            if session.scalar(select(exists().select_from(Edycja))):
                print("Dane już istnieją, pomijam generowanie.")
                return
            seed(session)
        print("Generowanie danych zakończone")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
