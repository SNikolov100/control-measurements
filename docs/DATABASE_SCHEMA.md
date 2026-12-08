# Database Schema

Simplified relationships (one-to-many unless marked otherwise).

```mermaid
flowchart LR
    Customer --> CustomerSite --> Equipment --> EquipmentLabStay --> Inspection --> InspectionHistory
    EquipmentType --> Equipment
    CustomerSite --> CustomerContact
```

```mermaid
flowchart LR
    Person ---|1:1| AppUser
    Person ---|1:1| Employee
    Employee ---|Many-to-many| Inspection
    Customer --> CustomerReminder --> CustomerReminderItem
    AppUser --> Notification
    AppUser --> SystemEmail
```

An employee can exist without a login account. An equipment item can have many historical stays, but at most one open stay. Each activity belongs to exactly one stay. Technical status, physical presence and validity are separate concepts.

Intake creates a stay and initial activity atomically for a customer-site batch. Handover closes the stay; completion alone does not. History and validity remain available after later visits. `DailyLaboratoryReport` stores generated reports and delivery state.

[Architecture](ARCHITECTURE.md) · [Permissions](PERMISSIONS.md)
