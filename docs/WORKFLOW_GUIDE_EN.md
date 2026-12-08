# Application User Guide

Use the menus available to your role. The online preview is for test data only.

## Administrator — initial setup

1. In **Settings**, complete Our company, System settings and Specialties. Configure the daily report recipient, time, weekdays and deadline period if needed.
2. Create employees and assign specialties; create equipment types with their default duration and validity interval.
3. In **Requests**, approve registrations. Users verify their email and complete their profile. Review employee requests, create or link an existing employee and select Employee or Operator. Resolve identity conflicts before linking.
4. Use Django admin to review permissions. Never share administrative accounts.

## Operator — laboratory work

| Task | Where / what to do |
| --- | --- |
| Register customer/equipment | **Customers**: add company, site and contacts. **Equipment**: select type and register equipment. |
| Receive equipment | **Laboratory → Equipment intake**: select customer/site, choose items or register a new one, configure activities and notes, review and confirm. |
| Assign work | **Activities**: open pending/interrupted activity, select active employees with the correct specialty. |
| Perform activity | Start, interrupt/resume, complete with result; add mandatory repair or failure notes. Cancel with reason when necessary. |
| Repair/reinspection | After a failed inspection register repair in the same stay; after successful repair register reinspection. |
| Handover | **Laboratory → Equipment handover**: select site and items, choose active recipient contact, provide a reason for non-ready items, review and confirm. Interrupt active work first. |
| Dashboard | **Laboratory → Laboratory Dashboard**: use report date and Valid until filters to see daily work, stock, ready items and deadlines. |
| Reminders | Open the customer/site reminder action, select equipment and allowed recipients, review and submit; check **Customer reminder history** for delivery state. |

## Employee — assigned work

Sign in, open **Activities**, choose an assigned activity and use Start, Interrupt/Resume or Complete when available. Only one active activity per employee is allowed. The general equipment registry is read-only. Report issues to the operator; do not edit another employee's activity.

## Daily checks

Review the dashboard, outstanding work and reminder delivery. The daily report is sent automatically when enabled. Email processing is asynchronous; allow a short delay and review status before resubmitting. During testing avoid concurrent reassignment/start of the same activity.

[Workflow](WORKFLOW_EN.md) · [Български](WORKFLOW_GUIDE_BG.md)
