# Database Schema

Simplified overview of the main domain models
and their relationships in Control Measurements.

## Main business relationships

```mermaid
flowchart TD
    Customer -->|1:N| CustomerSite
    CustomerSite -->|1:N| Equipment
    Equipment -->|1:N| EquipmentLabStay
    EquipmentLabStay -->|1:N| Inspection
    Inspection -->|1:N| InspectionHistory
```

## Personal data and employee relationships

```mermaid
flowchart TD
    Person ---|OneToOne| AppUser
    Person ---|OneToOne| Employee
    AppUser -.-|Optional OneToOne| Employee
```

An employee may exist without a user account.

The diagrams provide a simplified overview and
do not represent every database relationship.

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

## Equipment intake persistence

Successful equipment intake creates the following
records within a single atomic transaction:

- An open `EquipmentLabStay`.
- An initial `Inspection` with pending status.
- The corresponding inspection history.
- Equipment status history when the technical status changes.

The existing database constraint ensures that an
equipment item cannot have more than one open
laboratory stay.

All items in an intake batch belong to the same
customer site and share a common receipt timestamp.

Each equipment item is processed in a separate
transaction, allowing partial-success intake.

Temporary intake selection, activity configuration
and result reports are stored using Django sessions.

No dedicated intake batch model or additional
domain relationships are introduced.

### Intake permission migration

Migration `equipment.0003_alter_equipmentlabstay_options`
introduces the custom `equipment.receive_equipment`
permission on `EquipmentLabStay`.

The migration does not add or remove business data
fields or change model relationships.

[Architecture](ARCHITECTURE.md) · [Permissions](PERMISSIONS.md) · [Workflow (EN)](WORKFLOW_EN.md)
