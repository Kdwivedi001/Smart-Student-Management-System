# Smart Student Management & Analytics System
[![CI](https://github.com/Kdwivedi001/Smart-Student-Management-System/actions/workflows/ci.yml/badge.svg)](https://github.com/Kdwivedi001/Smart-Student-Management-System/actions)

A full-stack academic records and decision-support application with role-based access, relational data management, automated result analysis, explainable machine learning, and Excel reporting.

**Stack:** Python · Flask · SQLAlchemy · MySQL · HTML5 · CSS3 · JavaScript · scikit-learn · OpenPyXL · Docker · GitHub Actions

## Features

| Administration | Student portal |
| --- | --- |
| Student record management | Self-registration (configurable) |
| Attendance and marks CRUD | Personal attendance and assessment history |
| Cohort analytics and result distributions | Personalized academic recommendations |
| Consolidated Excel reports | Individual Excel reports |
| Activity audit log | Role-restricted access |

## Quick start (local demo)

Requires Python 3.11 or 3.12. Download or clone the repository, then open a terminal in its root folder.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
```

**Linux / macOS**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py
```

Visit **http://127.0.0.1:5000**. The terminal prints a randomly generated administrator password. The launcher creates a separate SQLite demo database, adds fictional student records, and rotates the demo administrator password on each launch. Student demo login: `demo1@example.test` / `DemoOnly123!`. Stop with Ctrl+C. Do not expose this development server publicly.

## Run with MySQL

1. Install MySQL Community Server 8.x and optionally MySQL Workbench.
2. Execute `mysql_setup.sql` after replacing its password placeholder with a strong random hexadecimal password. Do not commit the modified SQL file.
3. Copy `.env.example` to `.env`. Generate a key using `python -c "import secrets; print(secrets.token_hex(32))"` and set `SECRET_KEY`. Set `DATABASE_URL` to `mysql+pymysql://student_app:YOUR_PASSWORD@127.0.0.1:3306/student_system?charset=utf8mb4`.
4. From an activated virtual environment with dependencies installed, run:

```bash
python -m flask --app app init-db
python -m flask --app app create-admin
python -m flask --app app seed-demo  # optional, fictional records only
python -m flask --app app run
```

For Windows virtual environment activation use `.\.venv\Scripts\Activate.ps1`; for Linux/macOS use `source .venv/bin/activate`. If activation is blocked, invoke the virtual environment Python directly as in Quick start. Open http://127.0.0.1:5000 and sign in with the administrator account created above.

## Architecture

```mermaid
flowchart TD
    A[Admin and Student Browser] --> B[Flask HTTP Application]
    B --> C[Authentication and Authorization]
    B --> D[Academic Services]
    D --> E[SQLAlchemy ORM]
    E --> F[(MySQL / SQLite)]
    D --> G[Rules and Isolation Forest]
    D --> H[OpenPyXL Excel Export]
    C --> F
    B --> I[Audit Events]
    I --> F
```

| Component | Responsibility |
| --- | --- |
| `app.py` | Application factory, routes, HTTP security and CLI |
| `models.py` | Relational schema and constraints |
| `services.py` | Validation, record updates, password hashing and SQL aggregation |
| `security.py` | Login throttling and audit events |
| `analytics.py` | Explainable rules and cohort anomaly detection |
| `reports.py` | Formatted Excel workbook generation |
| `seed.py`, `demo.py` | Synthetic records and local demo launcher |
| `templates/`, `static/` | Responsive user interface and charts |
| `tests/` | Core and HTTP integration tests |
| `.github/workflows/ci.yml` | CI matrix for Python 3.11/3.12 with MySQL |
| `Dockerfile`, `compose.yaml` | Container deployment |

## Data and analytics

The schema contains `users`, `students`, `attendance`, `marks`, `login_attempts` and `audit_events`. One student account can have many attendance and assessment records. Unique constraints prevent duplicate daily attendance and subject/exam combinations. Foreign keys enforce referential integrity.

Attendance is present days divided by recorded days. Aggregate marks are total obtained divided by total possible marks. Missing data is shown as unavailable, not zero. A configurable implementation would require institution-specific grading policies; this prototype uses a 40% aggregate pass threshold and support suggestions below 60% marks or 75% attendance.

Isolation Forest identifies unusual attendance/score combinations in comparable course-semester cohorts with at least ten eligible students. It is not a validated failure predictor or a generative AI integration. Recommendations are deterministic rules; anomaly flags are advisory and require human review.

Excel reports include **Summary**, **Attendance**, and **Marks** worksheets with frozen headers, filters and safe text cells.

## Tests and continuous integration

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub Actions runs tests on both Python versions with a disposable MySQL database, as well as SQLite. The workflow is provided but has not yet run on GitHub. The MySQL test fixture drops tables in the disposable `student_ci` database; never point it at real data.

**Build verification:** six local core tests passed, including SQL aggregation, validation, cascade deletion, Excel exports, ML analysis, login throttling and audit persistence. Python compilation and JavaScript syntax checks passed. HTTP integration tests were not executed locally because Flask is unavailable in the build environment; live MySQL, Docker and cloud execution are unverified.

## Deployment

The Docker Compose configuration runs Gunicorn and MySQL with persistent storage and health checks. Configure `.env` with distinct URL-safe `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD` and `SECRET_KEY`, then:

```bash
docker compose up -d --build
docker compose exec web flask --app app create-admin
```

The application is bound to `127.0.0.1:8000`. For a cloud VM, use a TLS reverse proxy, private database network, backups and `COOKIE_SECURE=1`, `ALLOW_REGISTRATION=0`. Do not seed demo users on a public server. See the detailed guide for the deployment sequence. The database initializer supports fresh schema creation, not general versioned migrations.

## Documentation

- [Detailed implementation and execution guide](docs/implementation-guide.md)
- [Security model and limitations](SECURITY.md)
- [SQL query examples](sql_examples.sql)

This is a portfolio prototype, not a certified production student information system. GitHub hosting publishes the source; a running Flask application requires a server. No live deployment, benchmark or production security certification is claimed.
