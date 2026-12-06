# Smart Student Management & Analytics System

A resume-ready full-stack academic management prototype built with Python, Flask, HTML/CSS/JavaScript, SQLAlchemy (SQL), MySQL, openpyxl (Excel), scikit-learn and Docker. No paid AI service, API key or JavaScript CDN is required.

## Features

- Student registration and role-based login
- Administrative dashboard and student self-service
- Attendance and assessment CRUD, SQL aggregation and grade calculations
- Explainable academic insights and Isolation Forest anomaly detection
- Multi-sheet Excel exports, responsive UI and JavaScript charts
- MySQL deployment configuration, optional SQLite preview and Docker Compose

## Verification status

Six core tests passed in the build environment; Flask HTTP integration tests were skipped because Flask is unavailable. See the root README for the current CI configuration. Live MySQL and cloud deployment have not been verified. Fictional demo data only.

## 1. Install the tools

- Python 3.11 or 3.12: https://www.python.org/downloads/ (on Windows, select Add Python to PATH).
- VS Code: https://code.visualstudio.com/ (optional editor).
- MySQL Community Server and Workbench: https://dev.mysql.com/downloads/ (needed for the MySQL track, not the SQLite preview).
- Git: https://git-scm.com/downloads (optional until publishing).
- Docker Engine/Desktop and Compose: https://docs.docker.com/get-docker/ (optional until container deployment).
- Microsoft Excel or a compatible spreadsheet application to open the generated reports.

Extract the ZIP. Open the extracted project folder in VS Code and open Terminal. Run all commands from the folder containing app.py.

## 2. Quick start on Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

If activation is restricted, use `.\.venv\Scripts\python.exe` in place of `python` in the remaining commands (no activation required). If Python 3.11 is installed, use `py -3.11` instead. Paste the generated key into `.env`, replacing the placeholder value of `SECRET_KEY`. Leave `DATABASE_URL=sqlite:///students.db` and `COOKIE_SECURE=0` for local preview.

```powershell
python -m flask --app app init-db
python -m flask --app app create-admin
python -m flask --app app seed-demo
python -m flask --app app run
```

When prompted for the administrator email/password, enter your own email and a unique strong password (at least 8 characters; preferably 16+). No default administrator account is shipped. Open http://127.0.0.1:5000 in your browser. Stop the development server with Ctrl+C.

## 3. Linux/macOS quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
python -c 'import secrets; print(secrets.token_hex(32))'
# Edit .env and replace SECRET_KEY with the generated key.
python -m flask --app app init-db
python -m flask --app app create-admin
python -m flask --app app seed-demo
python -m flask --app app run
```

## 4. Use MySQL instead of SQLite (recommended final project)

1. Start MySQL Server 8.x and open MySQL Workbench. Connect with a local administrator account.
2. Open `mysql_setup.sql`. Replace the placeholder password with a strong randomly generated hexadecimal password (to avoid special URL character encoding), then execute the statements. Do not commit this edited SQL file with credentials.
3. Update `.env`:

```dotenv
SECRET_KEY=your-generated-secret-key
DATABASE_URL=mysql+pymysql://student_app:YOUR_RANDOM_PASSWORD@127.0.0.1:3306/student_system?charset=utf8mb4
COOKIE_SECURE=0
```

If the server rejects the account because of host configuration, create a dedicated user matching the connecting host rather than granting unrestricted remote access. If a password has special characters, percent-encode the password in the URL.

4. Run the same four Flask commands from step 2 (`init-db`, `create-admin`, `seed-demo`, `run`). The SQLite file and MySQL database are separate; changing the URL does not migrate old records.
5. In Workbench, use `USE student_system; SHOW TABLES; SELECT * FROM students;` to inspect the new database. Use `sql_examples.sql` for more SQL interview practice.

## 5. Try every feature

- Sign in as the administrator you created. The dashboard displays 12 fictional students if seeded, score/attendance means, support flags and result chart.
- Add a student or select an existing one from the directory. Edit name/course/roll/semester. Search by name, course or roll.
- Record attendance by date. Save again for the same date to change status. Delete incorrect entries.
- Record subject/exam marks (e.g., SQL, Midterm, 80 out of 100). The same subject/exam combination updates the record instead of duplicating it. Delete incorrect entries.
- Review grade, attendance, aggregate result and recommendations. Export Excel; open the Summary, Attendance and Marks worksheets.
- Sign out. Sign in as `demo1@example.test` with `DemoOnly123!` (demo data only). The student can view/export their own data, but cannot edit academic records or read other students' records.
- Register a new student from the public registration page. An empty dashboard shows Pending, not a false failure or zero attendance.
- Student deletion permanently deletes the associated user account, marks and attendance. Test only with dummy records.

## 6. Data model

```
users (id PK, email UNIQUE, password_hash, role)
  1 --- 0..1 students (id PK, user_id FK UNIQUE, roll UNIQUE, name, course, semester)
                   1 --- many attendance (id PK, student_id FK, day, status)
                   1 --- many marks (id PK, student_id FK, subject, exam, obtained, maximum)
```

Unique (student_id, day) for attendance; unique (student_id, subject, exam) for marks. Foreign keys cascade on account deletion. Check constraints and application validation prevent invalid values. SQL aggregation uses separate grouped subqueries and left joins so attendance rows do not multiply marks rows. The schema is generated by SQLAlchemy, not duplicated manually.

## 7. Analytics and AI

- Attendance % = present days / recorded days × 100.
- Aggregate score % = sum of obtained marks / sum of maximum marks × 100. This weights assessments by their maximum marks.
- Demo grade thresholds: A+ ≥90, A ≥80, B ≥70, C ≥60, D ≥40, otherwise F. Pass is aggregate ≥40. Missing marks are Pending.
- Support suggestion: recorded attendance below 75% or aggregate marks below 60%. These are illustrative project thresholds, not institutional policy. Means average students' percentages, excluding students with no relevant records.
- `analytics.py` trains an unsupervised Isolation Forest on attendance and marks percentages per course/semester, only when at least 10 comparable students each have at least five attendance entries and two assessments. It detects unusual patterns, not a future result prediction. High performance can also be unusual. Rules provide understandable recommendations even if ML data is insufficient. The model is not validated on real student outcomes and must not be used for punitive decisions.
- The project is a single academic-record set per student; it has no academic year/term archival model. Changing semester retains prior records. Add semester-specific records and configurable institutional grading for real use.

## 8. Project structure and learning order

```
student_system/
  app.py               Flask routes, login, roles, CSRF, exports, CLI
  models.py            SQL schema, connection and sessions
  services.py          Validation, password hashes, CRUD, SQL aggregates
  analytics.py         Rule-based and Isolation Forest insights
  reports.py           Excel generation and safe cell content
  seed.py              Fictional demonstration data
  templates/           HTML/Jinja pages (base, auth, dashboard, student)
  static/              Responsive CSS and JavaScript charts/search
  tests/               Unit tests and Flask HTTP integration tests
  mysql_setup.sql      MySQL database and dedicated account
  sql_examples.sql     SQL queries for learning and interviews
  requirements*.txt    Python dependencies
  .env.example         Configuration template
  Dockerfile           Container build definition
  compose.yaml         Web application and MySQL containers
  README.md            This guide
```

Build or study in this order: (1) schema and SQL, (2) Python services, (3) Flask authentication, (4) HTML/CSS, (5) attendance and marks CRUD, (6) analytics/JS charts, (7) Excel reporting, (8) test cases, (9) Git and deployment. Explain each module in interviews rather than only presenting the finished project.

## 9. Run tests

```bash
python -m pytest -q
```

The supplied tests cover validation, scrypt password hashing, duplicate record behavior, SQL aggregation, cascaded deletion, synthetic ML data, Excel content and injection mitigation, MySQL DDL compilation, plus HTTP registration, login, authorization, CSRF and export. The original build environment ran core tests with SQLite and generated MySQL DDL; it could not install Flask/PyMySQL because package networking was unavailable. Consequently the HTTP tests, actual MySQL connection, browser behavior and Docker deployment still need verification on your machine. Do not claim a live deployment until you have deployed and tested it.

## 10. Docker and cloud deployment

Use a Linux cloud VM (AWS EC2, Azure VM, Google Compute Engine, or similar). Cloud resources may cost money. A VM with sufficient RAM for MySQL and two Python workers (e.g., 4 GB for a small demo) is a reasonable starting point, not a verified sizing requirement. Install Docker and Compose using the official documentation for your OS. Copy the project to the VM (Git clone or secure file transfer). Keep the database private; Compose publishes only the web app to the VM loopback address.

For a local Docker trial, copy `.env.example` to `.env` and set these values (generate each secret separately with `python -c "import secrets; print(secrets.token_hex(32))"`):

```dotenv
SECRET_KEY=RANDOM_64_HEX_CHARACTERS
MYSQL_PASSWORD=RANDOM_HEX_PASSWORD
MYSQL_ROOT_PASSWORD=DIFFERENT_RANDOM_HEX_PASSWORD
COOKIE_SECURE=0
```

Compose overrides DATABASE_URL with the internal MySQL service address. Run:

```bash
docker compose up -d --build
docker compose logs -f web
# Once web is ready, press Ctrl+C to leave logs, then:
docker compose exec web flask --app app create-admin
# Optional only for a private demo:
docker compose exec web flask --app app seed-demo
```

On the same machine open http://127.0.0.1:8000. On a remote VM, use an SSH tunnel (`ssh -L 8000:127.0.0.1:8000 USER@VM_IP`) for a private demo.

For a public HTTPS deployment, point a domain/subdomain DNS A record at the VM and install a host-level reverse proxy such as Caddy. In its Caddyfile configure:

```caddyfile
students.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Replace the sample domain, allow inbound HTTPS (443), HTTP (80) for certificate issuance/redirect, and restricted SSH. Do not expose port 3306 or 8000 publicly. Reload Caddy, set `COOKIE_SECURE=1` in `.env` and run `docker compose up -d --force-recreate web`. Verify HTTPS login, report download, authorization and restart persistence. See https://caddyserver.com/docs/automatic-https and https://docs.docker.com/compose/ for installation and configuration. `docker compose down` preserves the database volume; `docker compose down -v` destroys it. Do not run the latter on data you need.

This is a portfolio prototype, not a production student information system. Before handling real records, add enrollment verification/invitation-only registration, email verification, password resets, login rate limiting, MFA for administrators, audit logging, backups with restore testing, database migrations, privacy/retention policies, dependency scanning, and performance/load testing. Use fictional data for public demos. In particular, public registration is intentionally open and does not verify roll-number ownership; do not pre-load real student data in this mode. No hosting account was provisioned and no actual deployment is claimed.

## 11. GitHub

To publish without Git commands, extract the ZIP, create an empty repository, choose **Add file → Upload files**, and upload the extracted files and folders (including the supplied dotfiles). Keep README.md and app.py at the repository root. Do not upload the ZIP itself.

Alternatively, create an empty repository on GitHub, then from the project directory:

```bash
git init
git add .
git commit -m "Build smart student management and analytics system"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/student-management-analytics.git
git push -u origin main
```

Replace YOUR_USERNAME. Check that `.env`, edited SQL credentials, local DB files and actual student records are not included. Add screenshots from your own running app and your actual live demo URL if deployed.

## 12. Resume description (only after you have run and understood the project)

**Smart Student Management & Analytics System | Python, Flask, MySQL, JavaScript, Excel, Scikit-learn, Docker**
- Developed a role-based academic management application for student records, attendance and assessment management with secure password hashing and server-side access control.
- Implemented SQL aggregation, interactive performance dashboards and automated multi-sheet Excel reporting.
- Integrated explainable academic recommendations and Isolation Forest anomaly detection using cohort-level data.
- Containerized the web application and MySQL database using Docker Compose. Mention cloud deployment only after completing it.
