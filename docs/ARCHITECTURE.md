# Architecture

Control Measurements is a modular Django monolith: seven applications share one PostgreSQL database. The server-rendered interface and initial REST API run in the same project.

## System overview

```mermaid
flowchart TB
    Browser["Browser / HTML interface"]
    APIClient["REST API client / Swagger UI"]
    subgraph Django["Control_measurements — Django application"]
        URL["URL routing and middleware"]
        Web["Django views / forms"]
        API["DRF views / serializers / permissions"]
        Services["Domain services"]
        Queries["Selectors / querysets"]
        ORM["Django models / ORM"]
        Templates["Django templates"]
        Mail["Django mail backend"]
        URL --> Web
        URL --> API
        Web --> Services
        Web --> Queries
        Web --> ORM
        Web --> Templates
        API --> ORM
        Services --> ORM
        Web --> Mail
        Queries --> ORM
    end
    Browser --> URL
    APIClient --> URL
    Templates --> Browser
    API -->|JSON response| APIClient
    ORM --> DB[(PostgreSQL)]
    Mail --> SMTP["Console or SMTP provider"]
```

Not every operation uses a service: simple CRUD can access the ORM through forms or serializers. The REST API currently covers authentication and equipment types.

## Application relationships

```mermaid
flowchart LR
    A[accounts]
    C[core]
    U[customers]
    E[employees]
    Q[equipment]
    I[inspections]
    P[public]

    A -->|employee request| E
    E -->|personal data and account link| A
    U -->|site equipment registration and queries| Q
    Q -->|customer site| U
    Q -->|intake, validity and unfinished activity queries| I
    I -->|stay and technical status| Q
    I -->|assignment and workload| E
    I -->|contact| U
    I -->|actor and permissions| A
    E -->|specialties| C
    Q -->|specialties| C
    P -->|company information| C
    C -->|access helpers| A
```

Arrows show key functional dependencies, not database cardinalities or a complete import graph.

| Application | Responsibility |
| --- | --- |
| `accounts` | Identity, registration, authentication and access control |
| `core` | Shared components, specialties and settings |
| `customers` | Customers, sites and contacts |
| `employees` | Employees, qualifications and approval requests |
| `equipment` | Equipment registry, types, status history, laboratory stays and intake workflows |
| `inspections` | Inspections, repairs, assignments, validity and activity history |
| `public` | Public information pages |

## Laboratory intake architecture

```mermaid
flowchart TD
    UI["Equipment intake interface"]
    V["Intake views / forms / formsets"]
    SS["Django session"]
    B["receive_equipment_batch()"]
    R["receive_equipment()"]
    S["register_pending_inspection()"]
    DB[("PostgreSQL")]
    Report["Intake result report"]

    UI --> V
    V <-->|selection and configuration| SS
    V -->|confirm| B
    B -->|each equipment item| R

    subgraph TX["Atomic transaction per item"]
        R -->|lock equipment and create stay| DB
        R --> S
        S -->|activity, status and history| DB
    end

    B -->|batch result| V
    V -->|store result| SS
    V -->|redirect| Report
    SS -->|result data| Report
```

The intake workflow uses Django sessions for temporary
equipment selection, activity configuration and result reporting.

Each equipment item is processed in an independent atomic
transaction through `receive_equipment()`.

The batch service requires autocommit mode and supports
partial-success processing.

Activity registration is delegated to the existing
inspection service to avoid duplicating business rules
and history handling.

No separate intake batch database model is introduced.

Future REST API endpoints should reuse the same
domain services.


[Database schema](DATABASE_SCHEMA.md) · [Permissions](PERMISSIONS.md) · [Workflow (EN)](WORKFLOW_EN.md) · [Работен процес (BG)](WORKFLOW_BG.md)
