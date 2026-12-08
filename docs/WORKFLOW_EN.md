# Laboratory Workflow

```mermaid
flowchart LR
    Registry[Customer and equipment] --> Intake[Receive]
    Intake --> Activity[Assign and perform activity]
    Activity --> Result{Result}
    Result -->|Passed inspection| Handover[Handover]
    Result -->|Failed| Repair[Repair]
    Repair -->|Successful repair| Recheck[Reinspection]
    Recheck --> Result
    Handover -->|Next visit| Intake
```

1. **Prepare:** configure company, settings, specialties, employees, customers, sites and equipment types.
2. **Receive:** select one customer site and the delivered items, register missing equipment, select activities and confirm. A new open laboratory stay and pending activity are recorded for each item.
3. **Work:** assign qualified employees, start, interrupt/resume if needed, and complete with result and notes. All assigned employees must be free to start; interruption releases them.
4. **Repair:** a failed inspection leads to repair. Successful repair requires reinspection; only successful periodic, extraordinary or repeat inspections renew validity.
5. **Handover:** select items from an open stay, choose an active site contact and confirm. Normally items are ready after a qualifying passed inspection. Return of unfinished equipment requires a reason; interrupt running work first. Pending/interrupted work is cancelled when returned, and previous validity is preserved.
6. **Monitor:** the dashboard shows daily activity, laboratory stock, ready items, open work and upcoming/overdue deadlines outside the laboratory. Send consolidated reminders for a company or a single site; review email history. Daily reports and assignment emails are processed in the background.

Intake and handover are all-or-nothing per site batch. Finishing an inspection does not physically hand over equipment. The next visit creates a new stay, preserving all history. Validity is calculated from the actual completion date and the equipment interval; an unexpired date alone does not prove technical fitness.

[User guide](WORKFLOW_GUIDE_EN.md) · [Български](WORKFLOW_BG.md)
