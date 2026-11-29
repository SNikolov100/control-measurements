# Application Workflow Guide

> Българска версия: [WORKFLOW_GUIDE_BG.md](WORKFLOW_GUIDE_BG.md)

This document describes the standard operational workflow in the
Control Measurements application.

> General operational logic: [WORKFLOW_EN.md](WORKFLOW_EN.md)


## Main Workflow

Initial Setup → Customer → Customer Site → Equipment →
Intake → Activity → Employee → Result → History →
Handover (planned)

**Development scope (2026-11-29):** the laboratory-stay
model, activity lifecycle, and dedicated equipment
intake workflow are implemented.

Operators can receive individual or multiple equipment
items through the application interface.

The dedicated physical handover workflow remains planned.

<details>
<summary><strong>1. Initial System Setup</strong></summary>

Before starting regular work, open the **Settings** menu and complete the initial system configuration.

### Our Company Details

Enter and verify the information about the company operating the system.

This information may be used throughout the application and in future generated documents.

### System Settings

Review and configure the available system settings.

Make sure that the selected values match the organization’s working process before registering customers, equipment, and activities.

### Specialties

Create the specialties used when registering employees and assigning work.

For each specialty:

1. Enter a clear name and short name.
2. Assign a unique code.
3. Add a description when clarification is needed.
4. Select a recognizable color.
5. Set the display order.
6. Confirm that the specialty is active.

Only create specialties that are actually used by the organization.

### Setup Checklist

Before continuing, verify that:

- [ ] Our company details are entered.
- [ ] System settings are reviewed.
- [ ] Required specialties are created.
- [ ] Specialty codes are unique.
- [ ] Active specialties are correctly marked.

The initial setup should be completed before employees, equipment, and activities are entered into the system.

</details>

<details>
<summary><strong>1A. Registration, Employee Records and Permissions</strong></summary>

This workflow is performed by users with the required administrative
permissions. An ordinary employee does not approve their own request.

1. The user registers with an email address and password (username optional).
2. An administrator approves the registration; the user then confirms the email address.
3. Once approved, the user completes the required personal profile information.
4. An administrator opens the `EmployeeRequest` and selects an action:
   - `CREATE` — create a new employee record;
   - `LINK` — link the account to an existing employee without an account;
   - `REJECT` — reject the request.
5. On employee approval, select a valid permission group.
6. For `LINK`, review the data and confirm identity before saving the merge.

### When Names or Phone Numbers Differ During `LINK`

- The dialog shows values from the existing employee record and the registered account.
- Choose the **source for the name** if the names differ.
- Choose the **source for the phone number** if the phone numbers differ.
- When names differ, explicitly confirm that both records refer to the same person.
- If other incompatible data block the link, review and correct those
  values rather than creating a duplicate employee record.
- After a successful link, check the shared `Person` and the `EmployeeHistory` entry.

For a rejected request, the administrative `Reconsider` action may
be used; the earlier rejection remains in the history.

`Person` stores personal data. Each `Employee` has a `Person`, but
may exist without an `AppUser`. Once linked, the account and employee
share the same `Person`. Name, phone and email are not maintained
as independent duplicate fields on `Employee`.

### Using the Employee List

The `Employees` list supports search, an `All` / `Active` / `Inactive`
filter and selection of multiple specialties. When several specialties
are selected, matching **any one** is sufficient. Search and filters
can be combined and are preserved across pages.

Access permissions are managed through **Django Admin → Groups**.
Group membership does not bypass application permission checks.

</details>

<details>
<summary><strong>2. Preparing Test Data</strong></summary>

### Preparing a development test scenario

Start with a disposable development database and a registered equipment item with appropriate technical status (normally `in_service` for a new test item), no unfinished activity and no open stay. Do not interpret `in_service` as evidence of physical location.

For standard functional testing, use
`Laboratory` → `Equipment intake`.

Successful intake automatically creates an open
`EquipmentLabStay`, an initial activity, and the
corresponding history records.

Direct ORM preparation of a laboratory stay is
permitted only in controlled development tests
of a specific model or service.

Do not modify production records directly or
clear existing inspection history to prepare test data.

A new stay is allowed after the preceding stay is closed. Closing a stay requires both handover timestamp and responsible user; the timestamp cannot precede receipt. For controlled model tests only, handover can be simulated after all test activities have ended. The complete handover operation remains planned.

### Test data checklist
- [ ] Intake creates a laboratory stay and an initial activity with `pending` status.
- [ ] Each equipment item is processed in a separate transaction during group intake.
- [ ] Bulk activity configuration skips equipment for which the selected activity is not allowed.
- [ ] Rejection of an individual item does not prevent processing of the remaining eligible items.
- [ ] The intake report displays the result of each item.
- [ ] Interrupted intake distinguishes `Unknown`from `Not processed`.
- [ ] Equipment outside the laboratory has no open stay and no available `New activity` action, even if `in_service`.
- [ ] A valid open stay with an eligible technical status and no unfinished activity enables `New activity` for an authorized user.
- [ ] A second open stay or a second unfinished activity is rejected by the appropriate database or service checks.
- [ ] Registering a periodic inspection sets `waiting_inspection`; repair and reinspection follow their own technical states.
- [ ] Employees offered for assignment have the required specialty and are eligible for work.
- [ ] Start and Resume require all assigned employees to be free; interruption releases them.
- [ ] Failed inspection leads to repair; passed repair leads to reinspection; only passed qualifying inspections renew validity.
- [ ] Cancellation restores the previous technical status and preserves validity and the open stay.
- [ ] Successful completion does not close the stay; handover and a later receipt preserve historical inspections and validity.

These checks are manual development checks, not a completed automated suite.

</details>

<details>
<summary><strong>3. Customer and Customer Site</strong></summary>

1. Search for an existing customer.
2. Create the customer if no matching record exists.
3. Select or create the customer site.
4. Add the responsible contact person when needed.

</details>

<details>
<summary><strong>4. Equipment Registration</strong></summary>

1. Open the equipment list for the selected customer site.
2. Use the general equipment registry search or the customer-site search and filters in `Equipment intake` before creating a new record.
3. Register the equipment if it does not already exist.
4. Confirm the identification and technical information.
5. Add an equipment image when available.
6. Save the record. Registration does not open a laboratory stay.
When a customer delivers multiple equipment items,
use the group intake workflow.

Unregistered equipment can be registered directly
through `Add new equipment`, subject to permissions.

The new equipment is automatically added to the
current selection. Physical receipt is recorded
only after final confirmation.

If intake is abandoned before confirmation,
the equipment remains registered in the system.
</details>

<details>
<summary><strong>4A. Equipment Intake</strong></summary>

### Step 1 — Customer and Site Selection

1. Open `Laboratory` → `Equipment intake`.
2. Select the customer.
3. Select the customer site if more than one
   active site exists.

Intake can also be started using `Receive equipment`
from the customer or customer-site detail page.

### Step 2 — Equipment Selection

1. Use the available search and filters.
2. Mark the physically delivered equipment.
3. Click `Add selected equipment`.
4. Check the `Selected equipment` counter.
5. Search for and add more equipment when necessary.

The current selection is preserved when changing
search criteria or filters.

Use `Clear selection` to discard the current selection.

Each intake batch contains equipment from a
single customer site.

### Step 3 — Activity Configuration

1. Click `Configure activities`.
2. Enter common intake notes when necessary.
3. Select an initial activity for each equipment item.
4. To configure multiple items, select a bulk activity
   and click `Apply activity`.
5. Review individual activities and notes.

A repair description is required for repair activities.

Bulk configuration applies only to equipment for
which the selected activity is allowed.

### Step 4 — Review and Confirmation

1. Click `Review intake`.
2. Review the customer, site, equipment, activities,
   and notes.
3. Click `Confirm intake`.

Successful intake creates a laboratory stay and
an initial pending activity.

### Step 5 — Intake Result

The `Intake result` page displays:

- `Total` — total equipment count;
- `Received` — successfully received;
- `Rejected` — rejected;
- `Not processed` — not processed;
- `Unknown` — unconfirmed operation result.

Review the reasons for unsuccessful results.

For an `Unknown` result, verify the actual equipment
state before attempting receipt again.

To start the next operation, use:

- `New intake for this site`;
- `Select another site`;
- `Select another customer`.

</details>

<details>
<summary><strong>5. Activity Creation</strong></summary>

1. Verify the equipment identification and the
   initial activity created during intake.
2. Before creating a subsequent activity, confirm
   that an open laboratory stay exists and there
   is no other unfinished activity.
3. Use `New activity` from the equipment registry, equipment details or customer site when available. The equipment registry also has a `New activity` filter.
4. Select an allowed type, enter the required information and save.
5. After successful registration, the preferred destination is the current customer site, subject to permissions.

| Technical status | Allowed types |
| --- | --- |
| `in_service` | Periodic, extraordinary, repair |
| `under_repair` | Repair |
| `waiting_reinspection` | Repeat inspection after repair |
| Other statuses | None |

No new activity may be registered while another is pending, in progress or interrupted. This applies even when no employees have yet been assigned. Direct requests are also checked on the server. Standalone calibration is no longer an activity type.

</details>

<details>
<summary><strong>6. Activity Processing</strong></summary>

The standard activity lifecycle is:

1. Activity created.
2. One or more qualified employees assigned.
3. Activity started when all assigned employees are active, qualified and free.
4. Result entered.
5. Activity completed or cancelled.
6. Changes recorded in the activity history.

After Assign, Start, Interrupt, Resume, Complete or Cancel, the preferred destination is the main Activities list, subject to access permissions.

</details>

### Interruption, resumption and history

- `Interrupt` releases the assigned team without completing the activity; the status becomes `Interrupted`.
- Operators may change assignments while `Pending` or `Interrupted`. `Resume` requires all assigned employees to be active, qualified and free; the start timestamp is reset.
- Employees with the required permissions can act only on their assigned inspections. Operators can act for employees without accounts.
- `Cancel` requires a reason. Open `Details` → `Activity history` to view events, actors, status transitions, assignment snapshots and results. Older activities may have no recorded history.
- A successful periodic, extraordinary or repeat inspection after repair sets `Valid until` using the local completion date and equipment-specific interval. A repair or unsuccessful result does not renew validity. Validity does not establish physical handover or current fitness.

An interrupted activity remains unfinished and prevents a new activity for that equipment. Cancellation restores the previous technical status and releases the team; it records an end time if work began. Completed and cancelled activities are terminal. Neither operation closes the laboratory stay.

<details>
<summary><strong>7. Repair Workflow</strong></summary>

1. Create a repair activity.
2. Assign an employee.
3. Start the repair.
4. Complete the repair when the work is finished.
5. After a successful repair, create a repeat inspection after repair.
6. Record the final inspection result.

A passed repair sets `waiting_reinspection`; a failed repair leaves `under_repair`. A passed repeat inspection sets `in_service` and renews validity. A failed repeat inspection returns the equipment to `under_repair`. Repairs do not renew validity. All these activities remain associated with the same open stay.

Repair activities may initially have no fixed completion date.

</details>


<details>
<summary><strong>8. Important Operator Rules</strong></summary>

- Search before creating a new record.
- Verify that the correct customer site is selected.
- Do not create duplicate equipment records.
- Use the available workflow actions instead of manually changing statuses.
- Confirm all delete operations carefully.
- Review the activity history when checking previous actions.
- Use the main lists to continue work after completing an operation.

</details>

## Physical handover and the next visit (planned interface)

The intended operator process is to select the customer and items physically leaving the laboratory, record the handover and responsible user, and resolve any unfinished activities explicitly with history and previous validity preserved. The handover screen and service are not yet implemented. `Complete` and `Cancel` do not perform physical handover. The next visit requires a new stay, not a new equipment record.

Do not use the technical status or the stored `Valid until` alone to infer physical location or current fitness. The current Activities overdue filter concerns activity deadlines; customer equipment overdue reports and internal workload reports are separate planned features.

Further reading: [Workflow overview](WORKFLOW_EN.md) · [Permissions](PERMISSIONS.md) · [Architecture](ARCHITECTURE.md).
