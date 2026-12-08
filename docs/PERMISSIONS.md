# Permissions and Access Control

Normal users progress through registration approval, email verification, profile completion and employee approval/linking. Access also requires the relevant permission and object scope.

| Operation | Visitor | Employee | Operator | Admin |
| --- | :---: | :---: | :---: | :---: |
| Public pages | Yes | Yes | Yes | Yes |
| Equipment registry/history | — | Read | Read/edit | Yes |
| Customer/site management | — | — | Yes | Yes |
| Employee registry | — | — | Read | Yes |
| Intake and handover | — | — | Yes | Yes |
| Activities | — | Assigned | All | All |
| Start / interrupt / complete | — | Assigned | Eligible | Eligible |
| Assign / cancel activities | — | — | Yes | Yes |
| Dashboard and customer reminders | — | — | Yes | Yes |
| Registration, employee requests, roles, settings | — | — | — | Yes |

`Employee` and `Operator` are Django groups; administrators are superusers. Default groups have 7 and 32 permissions respectively when created. Existing groups are not overwritten on later migrations; actual rights may differ if an administrator changes them.

Permission checks apply in middleware/views, DRF and domain operations as appropriate. State restrictions still apply to authorized users. Operators may perform eligible activity actions for employees without accounts. API authentication uses JWT or sessions; token refresh rotation/blacklisting is enabled.

[Architecture](ARCHITECTURE.md) · [User guide](WORKFLOW_GUIDE_EN.md)
