# Architecture

Control Measurements is a modular Django monolith with an HTML interface and a REST API. The cloud preview runs on AWS EC2 using Docker Compose.

```mermaid
flowchart TB
    Client[Browser / API client] -->|HTTPS| Nginx[Nginx]
    Nginx --> Django[Django / Gunicorn]
    Django <--> DB[(PostgreSQL)]
    Beat[Celery Beat] --> Redis[(Redis)]
    Redis --> Worker[Celery Worker]
    Worker <--> DB
    Worker --> Mail[Mailjet]
    Django <--> Media[Cloudinary]
```

Django handles requests, permissions and business rules. PostgreSQL stores business data and pending emails; Beat schedules tasks through Redis, and Worker sends emails. Nginx terminates HTTPS. Cloudinary stores images. Only Nginx exposes public ports.

## Modules

| App | Responsibility |
| --- | --- |
| `accounts` | Identity, registration, verification and access |
| `core` | Settings, specialties, dashboard and shared components |
| `customers` | Customers, sites and contacts |
| `employees` | Employees, specialties and approval requests |
| `equipment` | Equipment, types, laboratory stays, intake and handover |
| `inspections` | Activities, assignments, results, validity and history |
| `notifications` | Background emails, reminders and daily reports |
| `public` | Public information pages |

Forms and serializers validate input; domain services handle state changes; selectors provide reusable queries. Simple CRUD can use the ORM directly. HTML and API share business rules where applicable.

[Database schema](DATABASE_SCHEMA.md) · [Permissions](PERMISSIONS.md) · [Workflow](WORKFLOW_EN.md)
