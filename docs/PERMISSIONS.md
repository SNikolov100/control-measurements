# Permissions and Access Control

Control Measurements uses Django model permissions, custom inspection and laboratory permissions and account access states. An administrator is a superuser; `Employee` and `Operator` are Django groups.

## Account access

```mermaid
flowchart TD
    V[Visitor] --> A{Authenticated?}
    A -->|No| P[Public pages / login / registration]
    A -->|Yes| X{Active account?}
    X -->|No| DENY[Private access denied]
    X -->|Yes| S{Superuser?}
    S -->|Yes| ADMIN[Administrator]
    S -->|No| R{Registration approved?}
    R -->|No| WAIT[Pending or rejected registration]
    R -->|Yes| E{Email verified?}
    E -->|No| VERIFY[Email verification required]
    E -->|Yes| F{Person profile complete?}
    F -->|No| PROFILE[Profile completion required]
    F -->|Yes| L{Linked employee?}
    L -->|No| REQUEST[Employee request pending or rejected]
    L -->|Yes| READY[Ready: evaluate permissions]
    READY --> G[Group and individual permissions]
```

Public routes and limited account setup routes are exceptions to the private-access checks. A ready account still needs the relevant permission.

## Role matrix — intended business policy

| Operation | Anonymous | Employee | Operator | Admin |
| --- | :---: | :---: | :---: | :---: |
| Public pages | Yes | Yes | Yes | Yes |
| View equipment registry and history | — | Read-only | Yes | Yes |
| Register / edit equipment | — | — | Yes | Yes |
| View inspections | — | Assigned | All | All |
| Register an activity | — | — | Yes | Yes |
| Assign / reassign employees | — | — | Yes | Yes |
| Start / interrupt / complete activities | — | Assigned | All eligible | All eligible |
| Cancel activities | — | — | Yes | Yes |
| Act for employees without accounts | — | — | Yes | Yes |
| Approve registration / employee requests | — | — | — | Yes |
| Manage users, groups and permissions | — | — | — | Yes |
| Laboratory intake | — | — | Yes | Yes |
| Laboratory handover (planned) | — | — | Yes | Yes |

Activity permissions are subject to business-state and assignment checks. Equipment history visibility is not permission to operate on another employee's inspection.

### Laboratory intake permission

Physical equipment receipt requires the custom
`equipment.receive_equipment` permission.

The permission is intended for Operators and administrators.

It is enforced through route permissions, navigation
visibility, and the intake service layer.

Registering new equipment during intake additionally
requires `equipment.add_equipment`.

Employee users without the intake permission cannot
perform physical equipment receipt.

The permission is assigned through Django administration.

## Enforcement

```mermaid
flowchart LR
    W[HTML request] --> M[Access middleware]
    M --> R[Route permissions / view mixins]
    A[REST API request] --> D[DRF authentication and permissions]
    R --> O[Object scope where applicable]
    D --> O
    O --> B[Allowed operation / business validation]
    O --> F[Denied when unauthorized]
```

The current equipment-type API uses JWT or session authentication, ready-account checks and method-specific model permissions. Inspection querysets are restricted to assigned employees unless the user has `view_all_inspections`.

**Current configuration caveat:** this matrix is the intended policy, not an audit of the running database. The `Employee` group defaults in `accounts/role_defaults.py` still grant full model permissions on equipment. Default permissions are applied only when a group is created; actual group and individual permissions must be reviewed separately. The read-only policy and full-history visibility require verification before production use.

[Architecture](ARCHITECTURE.md) · [Database schema](DATABASE_SCHEMA.md) · [Workflow (EN)](WORKFLOW_EN.md)
