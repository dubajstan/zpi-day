import os

from dotenv import find_dotenv, load_dotenv
from sqlalchemy import URL, Engine, create_engine


def build_database_url() -> URL:
    load_dotenv(find_dotenv(usecwd=True))

    required = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST", "POSTGRES_DB")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Brak wymaganych zmiennych środowiskowych: "
            + ", ".join(missing)
            + ". Uzupełnij plik .env."
        )

    return URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )


def get_engine() -> Engine:
    return create_engine(build_database_url(), pool_pre_ping=True)
