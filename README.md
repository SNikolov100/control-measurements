# Control Measurements

**Laboratory and Equipment Inspection Management System**

[Open the online application](https://13.63.226.139/) — cloud preview (test data only; access requires approval).

Control Measurements is a web application for laboratories performing technical equipment inspections, repairs and control measurements. It manages equipment from physical receipt to handover, preserving activity history and inspection validity.

## Demo and testing

The online application is currently available for pilot testing.

Two test roles are available upon request:
- Operator — laboratory management and equipment workflows.
- Employee — assigned inspections and activity execution.

Access credentials are provided privately.

All data entered during the testing period should be fictional.
Image upload functionality can be freely tested, but images
containing real personal or confidential information should
not be uploaded.

All test data will be removed before the official production launch.
## Features

- Customers, sites, contacts, employees, equipment and specialties.
- Equipment intake and handover; inspection and repair workflows; employee assignments and activity history.
- Laboratory dashboard, validity deadlines and overdue equipment.
- Asynchronous registration emails, assignment notifications, customer reminders and scheduled laboratory reports.
- Role-based access, Django administration and REST API with Swagger documentation.

## Technology

| Layer | Technologies |
| --- | --- |
| Application | Python 3.14, Django, Django Templates, HTML, CSS, JavaScript |
| Database and API | PostgreSQL, Django ORM, Django REST Framework, Simple JWT, drf-spectacular |
| Background jobs | Celery, Redis |
| Email and images | Mailjet SMTP, Cloudinary |
| Deployment | Docker Compose, Gunicorn, Nginx, WhiteNoise, AWS EC2, ECR, Secrets Manager, Let's Encrypt |

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [Database](docs/DATABASE_SCHEMA.md) · [Permissions](docs/PERMISSIONS.md) · [Workflow EN](docs/WORKFLOW_EN.md) / [BG](docs/WORKFLOW_BG.md) · [User guide EN](docs/WORKFLOW_GUIDE_EN.md) / [BG](docs/WORKFLOW_GUIDE_BG.md) · [Changelog](CHANGELOG.md)

<details>
<summary><strong>Installation and local setup</strong></summary>

### Requirements

Python 3.14, PostgreSQL, Redis and Git. Run Celery on Linux/WSL2 (the cloud deployment uses Linux containers).

### 1. Clone and install

```bash
git clone https://github.com/SNikolov100/control-measurements.git
cd control-measurements
python -m venv .venv
```

Activate: PowerShell ` .\.venv\Scripts\Activate.ps1` or Linux/macOS `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
```

### 2. Configure

Copy `.env.example` to `.env`. Create a fresh PostgreSQL database and login role with access to it. Generate a unique secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set the following values in `.env`, replacing placeholders and using the actual database credentials:

```dotenv
DJANGO_ENV=development
DJANGO_SECRET_KEY=replace-with-generated-key
DJANGO_DEBUG=True
DJANGO_MAINTENANCE_MODE=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
PUBLIC_BASE_URL=http://127.0.0.1:8000
DB_NAME=control_measurements
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
EMAIL_MODE=console
USE_CLOUDINARY=False
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
```

Start PostgreSQL and Redis. For SMTP or Cloudinary, configure the corresponding variables in `.env.example`. Never commit credentials. The local Redis example assumes a local development instance, not a publicly accessible broker.

### 3. Initialize and run

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

In two additional Linux/WSL2 terminals with the project environment and accessible PostgreSQL/Redis services, start the background processes:

```bash
celery -A Control_measurements worker --loglevel=INFO --pool=prefork --concurrency=1 --queues=emails
```

```bash
celery -A Control_measurements beat --loglevel=INFO
```

Background email processing requires both processes. For a Windows-only local test, Celery's `--pool=solo` may be used for development; Windows is not the supported production Celery platform.

Open [Application](http://127.0.0.1:8000/) · [Admin](http://127.0.0.1:8000/admin/) · [Swagger](http://127.0.0.1:8000/api/docs/).

Default groups are created by migrations. Review permissions before inviting users. Existing databases from the retired migration baseline need a reviewed migration procedure and verified backup; do not reset migration history on a live database.

</details>

---

Copyright (c) 2026 slavi6. All rights reserved.

The source code is publicly available for evaluation and testing.

Commercial use, redistribution, sublicensing, sale, and incorporation
of this software into another product are not permitted without prior
written permission from the copyright holder.
