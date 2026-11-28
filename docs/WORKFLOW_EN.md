# Typical Operational Workflow

> Българска версия: [WORKFLOW_BG.md](WORKFLOW_BG.md)

This document describes the general operational logic of the  
**Control Measurements** application.

Its purpose is to help testers and future operators understand the
relationship between customers, customer sites, contact persons,
equipment, employees and activities.
---
## Important Equipment Status Rule

Three independent facts describe an equipment item:

| Information | Meaning |
| --- | --- |
| Technical status | Whether equipment is in service, awaiting inspection, under repair, etc. |
| Laboratory stay | Physical receipt and handover, recorded separately in `EquipmentLabStay`. An open stay means the item is in the laboratory. |
| Activity status | Pending, in progress, interrupted, completed or cancelled inspection or repair. |

Registering equipment does not record physical receipt. An item with `in_service` may be inside or outside the laboratory. Creating or completing an activity does not open or close a laboratory stay.

**Current development scope (2026-11-28):** the laboratory-stay model, activity eligibility checks and lifecycle operations are implemented. Dedicated receipt and handover services and screens are planned; the stay must already exist before an activity can be created. Developers have verified stays using controlled ORM operations in a development database, not a production operator workflow.

See the [practical guide](WORKFLOW_GUIDE_EN.md) and [access permissions](PERMISSIONS.md).

---

## 1. Employees and Specialties

The system contains the employees who may participate in inspection and repair activities.

Each employee may be qualified in one or more specialties.

When employees are assigned to an activity, the application offers only
eligible employees with the specialty required for that particular activity.

A single employee or a team of several employees may be assigned to an
activity.

### Employees Without a Specialty

An employee may be registered without an acquired specialty.

Such an employee is considered a trainee or a person who is not yet
officially qualified to perform specialized work independently.

Until the required specialty has been acquired, the employee must not
be available for assignment to activities requiring that qualification.

### Personal Data and Application Access

`Person` is the shared source of personal information for employee
records and user profiles.

- Every `Employee` is linked to a `Person`.
- An `Employee` record can exist **without a login account**.
- `AppUser` represents application sign-in access. After a successful
  `LINK`, the account and employee record share **the same `Person`**.
- An employee's name, phone and email are read through `Person`
  rather than maintained as duplicated fields on `Employee`.

### Registration and Linking an Account to an Employee

1. A person registers with an email address and password; a username is optional.
2. The administrator approves the registration; the user then confirms the email address.
3. Once approved, the user completes the required personal profile information.
4. An administrator reviews the employee request (`EmployeeRequest`).
5. `CREATE` creates an employee record; `LINK` connects the account
   to an existing employee who has no account.
6. On employee approval, the administrator must select a valid permission group.

During `LINK`, the system compares existing personal information.
When names or phone numbers differ, the administrator chooses which
source to keep **independently for each field**. Different names also
require explicit confirmation that both records refer to the same
person. Other incompatible personal data may block the link until
resolved. The decision and selected sources are recorded in
`EmployeeHistory`.

A rejected request may be reviewed again using `Reconsider` according
to the administrative process; the prior rejection remains in history.

---

## 2. Customer and Customer Site

Equipment belongs to a customer company and is used at a specific
customer site, such as:

- a department;
- a workshop;
- an organizational unit;
- a production site;
- another operational location.

A primary contact person may be selected for each customer site.

This is usually the person who delivers the equipment and serves as the
main point of contact between the customer and the service provider.

Multiple equipment records may belong to the same customer site.

---

## 3. Receiving Previously Registered Equipment

When equipment is delivered, the operator identifies the existing record:

1. Find the customer and the correct customer site.
2. Find the equipment by its name/type, serial number, inventory number or other available identification. Use the existing equipment registry search; dedicated search and filters within the customer view are planned.
3. Verify its identification and technical information.
4. Record physical receipt by opening a laboratory stay (planned Intake operation). In the current development version, the stay must be prepared by a developer for testing.
5. Register the required activity if the equipment is eligible.

Only one stay may be open for the same equipment. A previous closed stay and all its activities remain part of its history. Recording receipt does not itself change the technical status or renew validity.

---

## 4. Receiving New Equipment

If the delivered equipment does not exist in the register, it must
first be registered.

### 4.1. Checking the Equipment Type

The operator checks whether the required equipment type already exists
in the equipment type register.

If the type does not exist:

1. Create a new equipment type.
2. Enter the required type information.
3. Return to the customer site.

### 4.2. Registering the Specific Equipment

After selecting the appropriate type, the operator:

1. Opens the customer and the appropriate customer site.
2. Selects the contact person or primary responsible person.
3. Creates a new equipment record.
4. Selects the equipment type.
5. Enters the serial, registration or other identification number.
6. Enters the remaining available information.
7. Saves the equipment.
8. Records physical receipt in a laboratory stay (planned Intake operation).
9. Creates a new activity only when an open stay exists.

Creating the equipment only adds it to the register.

Creating an activity requires an existing open stay; it is not a receipt operation. The dedicated Intake interface is not yet available.

After the activity is created successfully, the operator returns to the
equipment list for the current customer site so that the next device
from the same delivery can be processed when the required stay exists.

---

## 5. Preparing and Starting an Inspection

After the equipment has been received, an appropriate activity is
created, for example:

- periodic inspection;
- extraordinary inspection;
- repair;
- repeat inspection after repair.

The allowed types depend on the current technical status: `in_service` permits periodic, extraordinary or repair; `under_repair` permits repair; `waiting_reinspection` permits repeat inspection. Other statuses do not permit registration. The `New activity` button and equipment registry filter also require an open stay and no unfinished activity (pending, in progress or interrupted). Server-side checks remain authoritative.

The normal process is:

1. Confirm that the equipment has an open stay and no unfinished activity. Use `New activity` when available.
2. Determine the required specialty.
3. Assign one employee or a team.
4. The employee list is filtered according to the required specialty.
5. Start the activity only when all assigned employees are active, qualified and free.

Starting the activity means that work on the equipment has actually
begun.

After assigning, starting, interrupting, resuming, completing or cancelling an activity, the preferred destination is the common activities list, subject to permissions.

---

### Interruption, resumption and history

- `Interrupt` releases the assigned team without completing the activity; the status becomes `Interrupted`.
- Operators may change assignments while `Pending` or `Interrupted`. `Resume` requires all assigned employees to be active, qualified and free; the start timestamp is reset.
- Employees with the required permissions can act only on their assigned inspections. Operators can act for employees without accounts.
- `Cancel` requires a reason. Open `Details` → `Activity history` to view events, actors, status transitions, assignment snapshots and results. Older activities may have no recorded history.
- A successful periodic, extraordinary or repeat inspection after repair sets `Valid until` using the local completion date and equipment-specific interval. A repair or unsuccessful result does not renew validity. Validity does not establish physical handover or current fitness.

Cancellation restores the previous technical status, records a reason, and releases the team if work was running. It does not close the stay or change previous validity. If work started, cancellation records its end time.

## 6. Completing an Inspection

After the inspection is performed, the operator records its result.

### Successful Result

When the result is successful:

1. Complete the activity as successful.
2. Store the result in the activity history.
3. Set the technical status to `in_service` and calculate `Valid until` from the local completion date and equipment-specific interval.
4. Keep the laboratory stay open until a separate physical handover is recorded.

### Unsuccessful Result

When the result is unsuccessful:

1. Complete the activity as unsuccessful.
2. Store the result in the activity history.
3. Mark the equipment as requiring repair.
4. Find it through the **Under Repair** (`under_repair`) filter.
5. Create a repair activity within the open stay if repair is required. The previous validity date is retained, but it does not prove current fitness.

---

## 7. Repair

A repair is a separate activity with its own lifecycle.

1. Find the equipment in the equipment list or through the under-repair filter.
2. Create a repair activity.
3. Assign an employee or team with the required specialty.
4. Start the repair.
5. Record the repair result when the work is completed.

A repair may have no predefined completion deadline.

Successful completion of the repair means that the repair work has been
performed. It does not automatically prove that the equipment now meets
the inspection requirements.

A successful repair sets `waiting_reinspection` and does not renew validity. A **Repeat Inspection After Repair** must then be registered in the same open stay.

If the repair is unsuccessful, the result remains in the history and
the equipment remains `under_repair`; a subsequent repair may be registered if appropriate.

---

## 8. Repeat Inspection After Repair

After a successful repair, the equipment must undergo another
inspection.

1. Create a “Repeat Inspection After Repair” activity.
2. Assign an employee or team with the required specialty.
3. Start the activity.
4. Perform the inspection.
5. Record a successful or unsuccessful result.

Only a successful repeat inspection confirms that the equipment may
return to normal service.

If the repeat inspection is unsuccessful, the equipment may be sent
for repair again.

---

## 9. Workflow Summary

```mermaid
flowchart TD
    A[Identify or register equipment] --> B[Open laboratory stay: planned Intake]
    B --> C[Register activity and assign team]
    C --> D[Start work and record result]
    D -->|Inspection passed| E[In service: renew validity]
    D -->|Inspection failed| F[Under repair]
    F --> G[Repair activity]
    G -->|Failed| F
    G -->|Passed| H[Waiting for reinspection]
    H --> I[Repeat inspection]
    I -->|Passed| E
    I -->|Failed| F
    E --> J[Physical handover: planned Handover]
```

The diagram shows a typical inspection/repair route. Interrupting and resuming work or cancelling an activity does not end the stay. A later visit creates another stay without losing earlier history or validity.

**Planned handover:** record the actual return time and responsible user; deal with unfinished work explicitly, retain its history and preserve previous validity. Returning equipment at the customer's request is a separate workflow, not an automatic consequence of completing or cancelling an activity. Dedicated services and screens are not yet implemented.

**Planned reporting:** overdue equipment outside the laboratory is distinguished from internal workload; notifications and scrapping/archiving workflows are still planned.

For current operating instructions see [Application Workflow Guide](WORKFLOW_GUIDE_EN.md).
