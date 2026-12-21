# VoltStock

Inventory API and dashboard for electronic components: track stock, prices and restocks, with a FastAPI backend, a PostgreSQL database and a NiceGUI web interface.

| | |
|---|---|
| Docker image | https://hub.docker.com/repository/docker/ay73/voltstock |
| Live demo | https://voltstock-production.up.railway.app/ |
| Postman collection | [`web project.postman_collection.json`](./web%20project.postman_collection.json) |
| Postman docs | [`postman docs (test api)`](https://asadaction666-2037632.postman.co/workspace/83bb1b50-0349-40aa-8bd6-1652966c2ba4/documentation/60868636-ddc266d4-b9ae-4444-b3c5-f8736705fb92)

## What it is

VoltStock keeps a catalogue of electronic components (name, category, price, quantity, description) and exposes it as a REST API. A small web dashboard sits on top of it for browsing, adding, editing and restocking components, and for seeing stock totals and low-stock warnings.

- REST API with FastAPI, interactive documentation at `/docs`
- PostgreSQL storage through SQLAlchemy
- NiceGUI dashboard for everyday use
- One command to create the database, the table and 19 sample components
- Runs locally with Docker Compose, or on any host with an external PostgreSQL

How the pieces connect:

```
browser  ->  NiceGUI (ui.py)  ->  FastAPI (app.py)  ->  SQLAlchemy  ->  PostgreSQL
```

## Run it locally

Requirements: Python 3.11+ and a local PostgreSQL 14+.

### 1. Install

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
```

Set the database values in `.env`:

```env
DB_USER=postgres
DB_PASS=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=voltstock
```

### 3. Create the database and load the sample data

```bash
python db/create_db.py
```

This creates the database, the `components` table and 19 sample rows. Running it again does not re-seed.

### 4. Start the API

```bash
uvicorn app:app --reload --port 8000
```

- API: http://localhost:8000
- Documentation: http://localhost:8000/docs

### 5. Start the dashboard

In a second terminal, with the same virtual environment:

```bash
python ui.py
```

- Dashboard: http://localhost:8080

## Run it with Docker

```bash
cp .env.example .env      # set DB_PASS at least
docker compose up --build
```

| Service | Port | What it is |
|---|---|---|
| `api` | 8000 | FastAPI, seeds the database on start |
| `ui` | 8080 | NiceGUI dashboard |
| `db` | internal | PostgreSQL 16, data kept in the `postgres_data` volume |

- API documentation: http://localhost:8000/docs
- Dashboard: http://localhost:8080

Open a psql shell in the database container:

```bash
docker compose exec db psql -U postgres -d voltstock -c "\dt"
```

`docker compose down` stops everything and keeps the data. `docker compose down -v` deletes the volume as well.

### Using the image with a hosted database

`docker-compose.yml` always connects the API to its own `db` container. For a hosted PostgreSQL (Neon and similar) run the image directly:

```bash
docker run -p 8000:8000 \
  -e DB_HOST=ep-xxxx.region.aws.neon.tech \
  -e DB_PORT=5432 \
  -e DB_USER=your_user \
  -e DB_PASS=your_password \
  -e DB_NAME=neondb \
  -e DB_SSLMODE=require \
  -e SKIP_CREATE_DB=1 \
  ay73/voltstock:latest
```

- `DB_SSLMODE=require` for any provider that requires TLS.
- `SKIP_CREATE_DB=1` when the database already exists and the user cannot create one.
- Run `python db/create_db.py` once against that database to create the table and seed it.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `DB_USER` | - | database user, required |
| `DB_PASS` | - | database password, required |
| `DB_HOST` | - | database host, required |
| `DB_PORT` | `5432` | database port |
| `DB_NAME` | - | database name, required |
| `DB_SSLMODE` | `prefer` | set to `require` for TLS-only providers |
| `SKIP_CREATE_DB` | `0` | set to `1` to skip `CREATE DATABASE` |
| `API_PORT` | `8000` | published API port in Compose |
| `UI_PORT` | `8080` | published dashboard port in Compose |
| `CORS_ORIGINS` | `http://localhost:8080` | comma-separated allowed origins |
