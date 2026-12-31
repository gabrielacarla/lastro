# Lastro

**Portuguese version:** [Read this README in Portuguese](README.md)

Lastro is a local tool for investigating inconsistencies across inventory records, CMDBs, and discovery and security tools.

Its purpose is to bring together observations from different sources, compare asset information, and preserve the evidence needed to understand when and why records stopped matching.

## The problem

Information about the same asset may appear differently depending on the tool, collection date, and record source.

An IP address may change, a hostname may be reused, and a machine may disappear from a particular collection without necessarily having been decommissioned.

Lastro treats these situations as matters for investigation, not as automatic conclusions.

## Project principles

- Asset reconciliation based on multiple attributes
- History of observations received from each source
- Preservation of original data and its provenance
- Distinction between confirmed, probable, and conflicting matches
- Recording of analyst decisions and justifications
- Evidence linked to identified inconsistencies

An observation does not automatically represent a new asset. Likewise, a discrepancy between records is not, by itself, enough to establish that a problem exists.

## Development

The project is under development. The back-end and database structure include models and migrations for data sources, collections, observations, reconciliation decisions, automated assessments, findings, and vulnerability records.

The API already supports registering data sources and importing inventory CSV files. The processing workflow validates records, calculates the file hash, preserves original data, normalizes known fields, and records rejected entries.

The reconciliation layer compares observations using hostname, MAC address, and IP address, classifying matches as confirmed, probable, or conflicting. The comparison separately records matching, divergent, and unavailable attributes. Hostname and MAC address are the principal identifiers; IP address is complementary, and an IP divergence does not independently determine a conflict.

Candidate observation searches consider only observations associated with active, human-confirmed decisions. Automated assessments remain separate from analyst decisions. During CSV import, each new valid observation is compared with eligible candidate observations. Assessments that meet the matching criteria are generated and persisted in the same transaction as the import, also recording the candidate observation used. Reimports of previously recognized files do not generate new assessments.

JSON import and remediation tracking are also planned.

## Documentation

- [Português (pt-br)](docs/pt-br/README.md)
- [English (en)](docs/en/README.md)

## Technologies

**Back-end:** Python, FastAPI, SQLAlchemy, and Pydantic

**Database:** PostgreSQL

**Migrations:** Alembic

**Local infrastructure:** Docker and Docker Compose

**Front-end:** React, TypeScript, and Vite

**Testing:** Pytest

## Local setup

Docker Compose starts the API and PostgreSQL.

Create your `.env` file from the example:

`Copy-Item .env.example .env`

Start the services:

`docker compose up --build -d`

Apply database migrations:

`docker compose exec api alembic upgrade head`

API documentation: http://localhost:8000/docs

API health: http://localhost:8000/health

Database health: http://localhost:8000/health/database

Run the back-end tests:

`docker compose exec api python -m pytest -v`

### Front-end

In a separate terminal, navigate to the frontend directory:

`cd frontend`

Install dependencies:

`npm install`

Start the development server:

`npm run dev`

The interface will be available at http://localhost:5173.

During development, the Vite proxy forwards `/findings` requests to the API at `http://localhost:8000`.

Check the code and production build:

`npm run lint`

`npm run build`

## Structure

```text
lastro/
├── .github/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── i18n/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── data/
│   └── samples/
├── docs/
│   ├── en/
│   └── pt-br/
├── compose.yaml
├── .env.example
├── LICENSE
├── README.en.md
└── README.md
```

## Sample data

The files in `data/samples/` contain fictional records for testing and demonstrating Lastro.

- [Data and scenario descriptions](data/samples/README.en.md)
- `inventario.csv`: records from an inventory source
- `discovery.csv`: records from a discovery source

The files use IP addresses reserved for documentation and do not represent real devices or environments.

## License

Distributed under the MIT License. See the [LICENSE](LICENSE) file.