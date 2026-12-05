# ZPI Day

## Instalacja

Wymagany jest Python 3.14+.

### macOS / Linux (`pip`)

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

### Windows PowerShell (`pip`)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

Jeśli PowerShell blokuje aktywację środowiska, możesz pominąć aktywację i
uruchomić pip bezpośrednio z wirtualnego środowiska:

```powershell
.\.venv\Scripts\python.exe -m pip install .
```

### Opcjonalnie: `uv` (macOS, Linux i Windows)

```bash
uv sync
```

## Uruchomienie PostgreSQL i utworzenie tabel

Wymagany jest Docker Desktop (Windows/macOS) lub Docker Engine z Docker Compose
(Linux).

1. Skopiuj przykładową konfigurację do `.env`.

   macOS / Linux:
   ```bash
   cp .env.example .env
   ```

   Windows PowerShell:
   ```powershell
   Copy-Item .env.example .env
   ```

   W razie potrzeby zmień wartości w `.env`. Polecenia uruchamiaj z katalogu
   projektu, w którym znajduje się ten plik, albo ustaw zmienne środowiskowe
   bezpośrednio.

2. Uruchom PostgreSQL (polecenie działa na wszystkich systemach):

   ```bash
   docker compose up -d --wait
   ```

3. Utwórz tabele z modeli SQLAlchemy.

   Przy instalacji przez `pip` (po aktywowaniu `.venv`):

   ```bash
   python -m zpi_day.db.init_db
   ```

   Przy użyciu `uv` (bez aktywowania środowiska):

   ```bash
   uv run python -m zpi_day.db.init_db
   ```

Polecenie można uruchamiać wielokrotnie: `create_all` tworzy brakujące tabele,
ale nie modyfikuje istniejących tabel. Do zmian schematu po wdrożeniu aplikacji
używaj migracji (np. Alembic).

`POSTGRES_HOST` w `.env` powinien wskazywać host dostępny dla procesu Pythona
(zwykle `localhost`, gdy aplikację uruchamiasz lokalnie).

## Wejście do PostgreSQL

```bash
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

W konsoli `psql` możesz wyświetlić tabele poleceniem `\dt`, a ze szczegółami
tabeli zapoznać się np. przez `\d+ projekty`. Wyjdź poleceniem `\q`.
