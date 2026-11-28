# Database Schema

Logical Django model diagram: 19 project-defined models in seven applications (six own models). Selected Django framework models are included for context.

## Model relationships

```mermaid
flowchart LR
    subgraph app_accounts["accounts"]
        direction TB
        AppUser["AppUser"]
        RegistrationStatusHistory["RegistrationStatusHistory"]
        Profile["Profile (legacy)"]
        Person["Person"]
    end
    subgraph app_core["core"]
        direction TB
        Specialty["Specialty"]
        CompanySettings["CompanySettings"]
        SystemSettings["SystemSettings"]
    end
    subgraph app_customers["customers"]
        direction TB
        Customer["Customer"]
        CustomerSite["CustomerSite"]
        CustomerContact["CustomerContact"]
    end
    subgraph app_employees["employees"]
        direction TB
        Employee["Employee"]
        EmployeeHistory["EmployeeHistory"]
        EmployeeRequest["EmployeeRequest"]
    end
    subgraph app_equipment["equipment"]
        direction TB
        EquipmentType["EquipmentType"]
        Equipment["Equipment"]
        EquipmentStatusHistory["EquipmentStatusHistory"]
        EquipmentLabStay["EquipmentLabStay"]
    end
    subgraph app_inspections["inspections"]
        direction TB
        Inspection["Inspection"]
        InspectionHistory["InspectionHistory"]
    end
    subgraph app_public["public"]
        direction TB
        PublicNote["No own models"]
    end
    subgraph framework["Django framework models"]
        direction TB
        Group["auth.Group"]
        Permission["auth.Permission"]
        ContentType["contenttypes.ContentType"]
        LogEntry["admin.LogEntry"]
        Session["sessions.Session"]
    end

    AppUser -->|"person: 0..1 : 0..1"| Person
    RegistrationStatusHistory -->|"user: 0..* : 1"| AppUser
    RegistrationStatusHistory -->|"changed_by: 0..* : 0..1"| AppUser
    Profile -->|"user: 0..1 : 1"| AppUser
    CustomerSite -->|"customer: 0..* : 1"| Customer
    CustomerContact -->|"site: 0..* : 1"| CustomerSite
    Employee -->|"user: 0..1 : 0..1"| AppUser
    Employee ---|"specialties: 0..* : 0..*"| Specialty
    Employee -->|"person: 0..1 : 1"| Person
    EmployeeHistory -->|"employee: 0..* : 1"| Employee
    EmployeeRequest -->|"user: 0..* : 1"| AppUser
    EmployeeRequest -->|"employee: 0..* : 0..1"| Employee
    EmployeeRequest -->|"reviewed_by: 0..* : 0..1"| AppUser
    EmployeeRequest -->|"reconsidered_from: 0..1 : 0..1"| EmployeeRequest
    EmployeeRequest -->|"reconsidered_by: 0..* : 0..1"| AppUser
    EquipmentType -->|"specialty: 0..* : 1"| Specialty
    Equipment -->|"customer_site: 0..* : 1"| CustomerSite
    Equipment -->|"equipment_type: 0..* : 1"| EquipmentType
    EquipmentStatusHistory -->|"equipment: 0..* : 1"| Equipment
    EquipmentLabStay -->|"equipment: 0..* : 1"| Equipment
    EquipmentLabStay -->|"received_by: 0..* : 1"| AppUser
    EquipmentLabStay -->|"handed_over_by: 0..* : 0..1"| AppUser
    Inspection -->|"lab_stay: 0..* : 1"| EquipmentLabStay
    Inspection -->|"customer_contact: 0..* : 0..1"| CustomerContact
    Inspection ---|"assigned_employees: 0..* : 0..*"| Employee
    InspectionHistory -->|"inspection: 0..* : 1"| Inspection
    InspectionHistory -->|"actor: 0..* : 0..1"| AppUser
    AppUser ---|"groups: 0..* : 0..*"| Group
    AppUser ---|"user_permissions: 0..* : 0..*"| Permission
    Group ---|"permissions: 0..* : 0..*"| Permission
    Permission -->|"content_type: 0..* : 1"| ContentType
    LogEntry -->|"user: 0..* : 1"| AppUser
    LogEntry -->|"content_type: 0..* : 0..1"| ContentType

    style app_accounts fill:#EDE9FE,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_core fill:#E2E8F0,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_customers fill:#CFFAFE,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_employees fill:#FEF3C7,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_equipment fill:#DBEAFE,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_inspections fill:#DCFCE7,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style app_public fill:#F1F5F9,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    style framework fill:#F3F4F6,stroke:#64748b,stroke-dasharray: 5 3,color:#0f172a
    classDef legacy fill:#fff7ed,stroke:#b45309,stroke-dasharray: 4 3,color:#111827
    class Profile legacy
```

**Legend:** arrows run from the declaring model to the referenced model. Labels show the relationship field and cardinality (source records per target : target records per source). `1` = exactly one; `0..1` = optional one; `0..*` = zero or more. Undirected lines indicate many-to-many relationships. The five automatic join tables, ordinary fields and indexes are omitted. `Profile` is a retained legacy model.

## Equipment lifecycle

```mermaid
flowchart TD
    subgraph equipment_app["equipment"]
        T["EquipmentType"]
        E["Equipment"]
        S["EquipmentLabStay"]
        H["EquipmentStatusHistory"]
        T -->|"1 to 0..*"| E
        E -->|"1 to 0..*"| S
        E -->|"1 to 0..*"| H
    end
    subgraph inspections_app["inspections"]
        I["Inspection"]
        IH["InspectionHistory"]
        I -->|"1 to 0..*"| IH
    end
    S -->|"1 to 0..*"| I
```

One equipment item may have many historical laboratory stays, but at most one open stay. Each activity belongs to a stay; finishing an activity does not close the stay.

[Architecture](ARCHITECTURE.md) · [Permissions](PERMISSIONS.md) · [Workflow (EN)](WORKFLOW_EN.md)
