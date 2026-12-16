from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    MetaData,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# ===== BASE =====

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def sa_enum(enum_cls: type[Enum], name: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda members: [m.value for m in members],
        validate_strings=True,
    )


# ===== ENUMY =====


class Status(str, Enum):
    ZAKONCZONE = "ZAKONCZONE"
    W_TRAKCIE = "W_TRAKCIE"


class StatusEtapu(str, Enum):
    OCENIONY = "OCENIONY"
    ODDANY = "ODDANY"
    W_TRAKCIE = "W_TRAKCIE"


class RodzajEtapu(str, Enum):
    WEWNETRZNY = "WEWNETRZNY"
    ZEWNETRZNY = "ZEWNETRZNY"


class Ocena(str, Enum):
    O_2 = "2"
    O_3 = "3"
    O_3_5 = "3.5"
    O_4 = "4"
    O_4_5 = "4.5"
    O_5 = "5"


class FormatPliku(str, Enum):
    PDF = "PDF"
    PPTX = "PPTX"
    PNG = "PNG"
    JPEG = "JPEG"


class Tytul(str, Enum):
    LICENCJAT = "licencjat"
    INZYNIER = "inzynier"
    MAGISTER = "magister"
    MAGISTER_INZYNIER = "magister inzynier"
    DOKTOR = "doktor"
    DOKTOR_HABILITOWANY = "doktor habilitowany"
    PROFESOR = "profesor"


class TypOsoby(str, Enum):
    PRACOWNIK = "PRACOWNIK"
    STUDENT = "STUDENT"


# ===== OSOBA I ADMINISTRATOR =====


class Osoba(Base):
    __tablename__ = "osoby"

    id: Mapped[int] = mapped_column(primary_key=True)
    typ: Mapped[TypOsoby] = mapped_column(sa_enum(TypOsoby, "typ_osoby"), nullable=False)
    id_usos: Mapped[str] = mapped_column(String(64), unique=False, nullable=False)
    imie: Mapped[str] = mapped_column(String(100), nullable=False)
    nazwisko: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    tytul_naukowy: Mapped[Tytul | None] = mapped_column(
        sa_enum(Tytul, "tytul"), nullable=True
    )
    nr_indeksu: Mapped[str | None] = mapped_column(
        String(32), unique=True, nullable=True
    )


class Administrator(Base):
    __tablename__ = "administratorzy"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    haslo: Mapped[str] = mapped_column(String(255), nullable=False)


# ===== EDYCJA, ETAP, WYMAGANIA =====


class Edycja(Base):
    __tablename__ = "edycje"

    id: Mapped[int] = mapped_column(primary_key=True)
    rok: Mapped[int] = mapped_column(unique=True, nullable=False)
    status: Mapped[Status] = mapped_column(sa_enum(Status, "status"), nullable=False)
    termin_zgloszen: Mapped[date] = mapped_column(Date, nullable=False)


class WymaganiaEdycji(Base):
    __tablename__ = "wymagania_edycji"

    id: Mapped[int] = mapped_column(primary_key=True)
    edycja_id: Mapped[int] = mapped_column(
        ForeignKey("edycje.id", ondelete="CASCADE"), nullable=False
    )
    opis: Mapped[str] = mapped_column(String(1000), nullable=False)
    kryteria_oceniania: Mapped[str] = mapped_column(String(1000), nullable=False)


class Etap(Base):
    __tablename__ = "etapy"

    id: Mapped[int] = mapped_column(primary_key=True)
    edycja_id: Mapped[int] = mapped_column(
        ForeignKey("edycje.id", ondelete="CASCADE"), nullable=False
    )
    nazwa: Mapped[str] = mapped_column(String(200), nullable=False)
    termin_oddania: Mapped[date] = mapped_column(Date, nullable=False)
    rodzaj: Mapped[RodzajEtapu] = mapped_column(
        sa_enum(RodzajEtapu, "rodzaj_etapu"), nullable=False
    )


class WymaganiaEtapu(Base):
    __tablename__ = "wymagania_etapu"

    id: Mapped[int] = mapped_column(primary_key=True)
    etap_id: Mapped[int] = mapped_column(
        ForeignKey("etapy.id", ondelete="CASCADE"), nullable=False
    )
    opis: Mapped[str] = mapped_column(String(1000), nullable=False)
    kryteria_oceniania: Mapped[str] = mapped_column(String(1000), nullable=False)


# ===== PROJEKT, KOMISJA =====


class Projekt(Base):
    __tablename__ = "projekty"

    id: Mapped[int] = mapped_column(primary_key=True)
    edycja_id: Mapped[int] = mapped_column(
        ForeignKey("edycje.id", ondelete="RESTRICT"), nullable=False
    )
    opiekun_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="RESTRICT"), nullable=False
    )
    nazwa: Mapped[str] = mapped_column(String(255), nullable=False)
    cel: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[Status] = mapped_column(sa_enum(Status, "status"), nullable=False)


class ProjektStudent(Base):
    __tablename__ = "projekty_studentow"

    projekt_id: Mapped[int] = mapped_column(
        ForeignKey("projekty.id", ondelete="CASCADE"), primary_key=True
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="CASCADE"), primary_key=True
    )


class Komisja(Base):
    __tablename__ = "komisje"

    id: Mapped[int] = mapped_column(primary_key=True)
    projekt_id: Mapped[int] = mapped_column(
        ForeignKey("projekty.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    przewodniczacy_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="RESTRICT"), nullable=False
    )
    data_powolania: Mapped[date] = mapped_column(Date, nullable=False)


class KomisjaRecenzent(Base):
    __tablename__ = "komisje_recenzentow"

    komisja_id: Mapped[int] = mapped_column(
        ForeignKey("komisje.id", ondelete="CASCADE"), primary_key=True
    )
    pracownik_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="CASCADE"), primary_key=True
    )


# ===== REALIZACJA ETAPU, OCENY =====


class RealizacjaEtapu(Base):
    __tablename__ = "realizacje_etapow"
    __table_args__ = (UniqueConstraint("projekt_id", "etap_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    projekt_id: Mapped[int] = mapped_column(
        ForeignKey("projekty.id", ondelete="CASCADE"), nullable=False
    )
    etap_id: Mapped[int] = mapped_column(
        ForeignKey("etapy.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[StatusEtapu] = mapped_column(
        sa_enum(StatusEtapu, "status_etapu"), nullable=False
    )


class OcenaCzastkowa(Base):
    __tablename__ = "oceny_czastkowe"

    id: Mapped[int] = mapped_column(primary_key=True)
    realizacja_etapu_id: Mapped[int] = mapped_column(
        ForeignKey("realizacje_etapow.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    recenzent_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="RESTRICT"), nullable=False
    )
    wartosc: Mapped[Ocena] = mapped_column(sa_enum(Ocena, "ocena"), nullable=False)
    komentarz: Mapped[str] = mapped_column(String(2000), nullable=False)
    data_wystawienia: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OcenaKoncowa(Base):
    __tablename__ = "oceny_koncowe"

    id: Mapped[int] = mapped_column(primary_key=True)
    projekt_id: Mapped[int] = mapped_column(
        ForeignKey("projekty.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    wystawiajacy_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="RESTRICT"), nullable=False
    )
    wartosc: Mapped[Ocena] = mapped_column(sa_enum(Ocena, "ocena"), nullable=False)
    komentarz: Mapped[str] = mapped_column(String(2000), nullable=False)
    data_wystawienia: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OcenaCzastkowaWymaganiaEtapu(Base):
    __tablename__ = "oceny_czastkowe_wymagania_etapu"

    ocena_czastkowa_id: Mapped[int] = mapped_column(
        ForeignKey("oceny_czastkowe.id", ondelete="CASCADE"), primary_key=True
    )
    wymagania_etapu_id: Mapped[int] = mapped_column(
        ForeignKey("wymagania_etapu.id", ondelete="CASCADE"), primary_key=True
    )


class OcenaKoncowaWymaganiaEdycji(Base):
    __tablename__ = "oceny_koncowe_wymagania_edycji"

    ocena_koncowa_id: Mapped[int] = mapped_column(
        ForeignKey("oceny_koncowe.id", ondelete="CASCADE"), primary_key=True
    )
    wymagania_edycji_id: Mapped[int] = mapped_column(
        ForeignKey("wymagania_edycji.id", ondelete="CASCADE"), primary_key=True
    )


# ===== WĄTEK, WPISY =====


class Watek(Base):
    __tablename__ = "watki"

    id: Mapped[int] = mapped_column(primary_key=True)
    realizacja_etapu_id: Mapped[int] = mapped_column(
        ForeignKey("realizacje_etapow.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )


class Wpis(Base):
    __tablename__ = "wpisy"

    id: Mapped[int] = mapped_column(primary_key=True)
    watek_id: Mapped[int] = mapped_column(
        ForeignKey("watki.id", ondelete="CASCADE"), nullable=False
    )
    autor_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="RESTRICT"), nullable=False
    )
    data: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Komentarz(Base):
    __tablename__ = "komentarze"

    wpis_id: Mapped[int] = mapped_column(
        ForeignKey("wpisy.id", ondelete="CASCADE"), primary_key=True
    )
    tresc: Mapped[str] = mapped_column(String(2000), nullable=False)


class WersjaPracy(Base):
    __tablename__ = "wersje_pracy"

    wpis_id: Mapped[int] = mapped_column(
        ForeignKey("wpisy.id", ondelete="CASCADE"), primary_key=True
    )
    numer: Mapped[int] = mapped_column(nullable=False)


class Plik(Base):
    __tablename__ = "pliki"

    id: Mapped[int] = mapped_column(primary_key=True)
    wersja_pracy_id: Mapped[int] = mapped_column(
        ForeignKey("wersje_pracy.wpis_id", ondelete="CASCADE"), nullable=False
    )
    nazwa: Mapped[str] = mapped_column(String(255), nullable=False)
    sciezka: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    format: Mapped[FormatPliku] = mapped_column(
        sa_enum(FormatPliku, "format_pliku"), nullable=False
    )
    rozmiar_bajtow: Mapped[int] = mapped_column(nullable=False)


class Odnosnik(Base):
    __tablename__ = "odnosniki"

    id: Mapped[int] = mapped_column(primary_key=True)
    wersja_pracy_id: Mapped[int] = mapped_column(
        ForeignKey("wersje_pracy.wpis_id", ondelete="CASCADE"), nullable=False
    )
    adres: Mapped[str] = mapped_column(String(2048), nullable=False)


# ===== DEKLARACJA DOSTĘPNOŚCI =====


class DeklaracjaDostepnosci(Base):
    __tablename__ = "deklaracje_dostepnosci"
    __table_args__ = (UniqueConstraint("pracownik_id", "edycja_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pracownik_id: Mapped[int] = mapped_column(
        ForeignKey("osoby.id", ondelete="CASCADE"), nullable=False
    )
    edycja_id: Mapped[int] = mapped_column(
        ForeignKey("edycje.id", ondelete="CASCADE"), nullable=False
    )
    liczba_projektow_jako_recenzent: Mapped[int] = mapped_column(nullable=False)
    liczba_projektow_jako_przewodniczacy: Mapped[int] = mapped_column(nullable=False)
    data_zlozenia: Mapped[date] = mapped_column(Date, nullable=False)
