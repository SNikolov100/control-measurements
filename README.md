# Control Measurements

**Laboratory and Equipment Inspection Management System**

Control Measurements is a web-based application for laboratories performing technical equipment inspections, repairs, and control measurements. It centralizes customer and equipment records, laboratory intake, employee assignments, inspection validity, and operational history.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Application development |
| Django | Web application framework |
| PostgreSQL | Relational database |
| Django ORM | Database access and management |
| Django REST Framework | REST API development |
| Simple JWT | JWT authentication |
| drf-spectacular | OpenAPI and Swagger documentation |
| HTML5, CSS3, JavaScript | User interface |
| Django Templates | Server-side HTML rendering |
| WhiteNoise | Static file management |
| Mailjet SMTP | Email delivery |
| Git and GitHub | Version control |

## Project Status

The project is under active development.

Implemented: core management features, user registration and access control, inspection workflows, laboratory stay tracking, individual and group equipment intake, inspection validity, and an initial REST API with interactive documentation.

Planned: physical equipment handover, laboratory dashboard, advanced reporting, notifications, additional REST API endpoints, asynchronous processing, and comprehensive automated testing.

**Documentation:** [Workflow (EN)](docs/WORKFLOW_EN.md) · [Workflow (BG)](docs/WORKFLOW_BG.md) · [User guide (EN)](docs/WORKFLOW_GUIDE_EN.md) · [User guide (BG)](docs/WORKFLOW_GUIDE_BG.md) · [Architecture](docs/ARCHITECTURE.md) · [Database schema](docs/DATABASE_SCHEMA.md) · [Permissions](docs/PERMISSIONS.md) · [Changelog](CHANGELOG.md)

<details>
<summary><strong>Installation and Local Setup</strong></summary>

### Prerequisites

- Python 3.14 recommended (current development environment).
- PostgreSQL.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/SNikolov100/control-measurements.git
cd control-measurements
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and configure the required environment variables.

Generate a unique Django secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Example local configuration:

```dotenv
DJANGO_SECRET_KEY=replace-with-your-generated-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=control_measurements
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432

EMAIL_MODE=console
```

Use `.env.example` for additional email configuration options.

Never commit environment files, passwords, API keys, or other secrets to the repository.

### 5. Prepare the database

Create a PostgreSQL database and configure the connection parameters in `.env`.

**Migration notice:** The project uses a revised migration baseline. A fresh database is recommended for new installations. Existing databases from earlier development versions require a reviewed migration procedure and a verified backup before upgrading.

### 6. Apply migrations

```bash
python manage.py migrate
```

### 7. Create a superuser

```bash
python manage.py createsuperuser
```

### 8. Run the development server

```bash
python manage.py runserver
```

The application is available at:

| Resource | URL |
| --- | --- |
| Application | http://127.0.0.1:8000/ |
| Django Administration | http://127.0.0.1:8000/admin/ |
| Swagger API Documentation | http://127.0.0.1:8000/api/docs/ |
| OpenAPI Schema | http://127.0.0.1:8000/api/schema/ |

Use Django Administration to configure groups and permissions according to the required user roles. Grant `equipment.receive_equipment` to Operators responsible for laboratory intake.

### Verify the installation

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
```

</details>

---

Copyright (c) 2026 slavi6. All rights reserved.

The source code is publicly available for evaluation and testing.

Commercial use, redistribution, sublicensing, sale, and incorporation
of this software into another product are not permitted without prior
written permission from the copyright holder.
