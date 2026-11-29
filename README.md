# Control Measurements

**Laboratory and Equipment Inspection Management System**

## Project Overview

Control Measurements is a web-based application designed to manage laboratory operations, technical equipment inspections, repairs, customers, and employees.

The application provides a centralized environment for organizing equipment-related activities, managing employee workloads, monitoring inspection validity, and maintaining a detailed history of technical operations.

The project is developed as a practical software solution for laboratories performing technical control measurements, equipment inspections, and repairs.

## Project Objectives

- Digitize laboratory processes and reduce manual administrative work.
- Improve the organization and management of technical equipment.
- Maintain traceability throughout the equipment inspection lifecycle.
- Manage employee assignments, qualifications, and workloads.
- Monitor equipment inspection validity and technical status.
- Provide controlled access to information and operations.
- Establish an extensible foundation for future automation and reporting.

## Key Features

- Customer, customer site, and contact management.
- Equipment registry and equipment type management.
- Employee and specialty management.
- User registration, email verification, and administrative approval.
- Permission-based access control.
- Periodic inspections, extraordinary inspections, repairs, and reinspections.
- Employee assignment and workload management.
- Activity registration, interruption, resumption, completion, and cancellation.
- Equipment laboratory stay tracking.
- Individual and group equipment intake.
- Customer-site equipment selection, search, and availability filtering.
- Bulk activity configuration and intake result reporting.
- Partial-success processing with independent transactions per equipment item.
- Inspection validity calculation and tracking.
- Equipment status and activity history.
- Search, filtering, and pagination.
- Company and system settings.
- Initial REST API implementation with interactive API documentation.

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

The core management features, inspection workflows,
laboratory stay architecture, equipment intake workflow,
and initial REST API are implemented.

Equipment intake supports individual and group receipt,
customer-site selection, activity configuration,
transactional processing, and partial-success reporting.

Dedicated laboratory handover, laboratory dashboard,
advanced reporting, notifications, additional API endpoints,
asynchronous processing, and comprehensive automated
testing are planned or under development.

## Installation and Local Setup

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

Use Django Administration to configure groups and permissions according to the required user roles.

## Testing and Verification

Run Django system checks:

```bash
python manage.py check
```

Check for missing migrations:

```bash
python manage.py makemigrations --check --dry-run
```

Run the available automated tests:

```bash
python manage.py test
```

Manual functional verification is performed during development. Comprehensive automated regression testing is planned.

## Documentation

### Application Documentation

- Workflow overview: [English](docs/WORKFLOW_EN.md) | [Български](docs/WORKFLOW_BG.md)
- Application guide: [English](docs/WORKFLOW_GUIDE_EN.md) | [Български](docs/WORKFLOW_GUIDE_BG.md)


### Technical Documentation

- [Project Architecture](docs/ARCHITECTURE.md)
- [Database Schema and Relationships](docs/DATABASE_SCHEMA.md)
- [Permissions and Access Control](docs/PERMISSIONS.md)

### Version History

- [Changelog](CHANGELOG.md)

## License

Copyright (c) 2026 slavi6. All rights reserved.

The source code is publicly available for evaluation and testing.

Commercial use, redistribution, sublicensing, sale, and incorporation
of this software into another product are not permitted without prior
written permission from the copyright holder.