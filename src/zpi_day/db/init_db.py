from zpi_day.db.engine import get_engine
from zpi_day.db.models import Base


def main() -> None:
    engine = get_engine()
    try:
        with engine.begin() as connection:
            Base.metadata.create_all(connection)
        print(f"Struktura bazy gotowa ({len(Base.metadata.tables)} tabel).")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
