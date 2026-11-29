# Changelog

All notable changes to Control Measurements will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Individual and group equipment intake workflows.
- Customer and customer-site selection with automatic
  selection when only one active site is available.
- Equipment availability filtering, searching,
  and session-based selection.
- Registration of new equipment during intake.
- Dynamic activity forms and bulk activity configuration.
- Common and equipment-specific intake notes.
- Independent transactional processing of each equipment item.
- Partial-success intake reports with received, rejected,
  unknown, and not-processed results.
- Dedicated Laboratory navigation and direct intake
  entry points from customer and customer-site pages.
- Equipment laboratory stay tracking, including physical receipt and handover timestamps and responsible users.
- Database constraints preventing multiple open laboratory stays for the same equipment, invalid handover dates, and inconsistent handover information.
- Inspection activity history covering registration, employee assignment, start, interruption, resumption, completion, and cancellation.
- Historical inspection validity dates and current equipment validity tracking across laboratory stays.
- Inspection interruption and resumption workflows.
- Employee workload management and protection against simultaneous active assignments.
- New activity filter in the equipment registry.
- EquipmentType REST API with list, create, and detail operations.
- JWT and session-based API authentication.
- Interactive Swagger documentation and OpenAPI schema generation.
- `Person` as the shared source of personal information for employees and associated user accounts.
- User registration, administrative approval, and email verification with token expiration and rate limiting.
- Mailjet SMTP integration for email notifications.
- Employee request approval and account-to-employee linking workflows.
- Administrative reconsideration of rejected registrations and employee requests, with preserved history.
- Independent name and phone conflict resolution during employee linking, including identity confirmation and decision history.
- Combined specialty and active-status filters in the employee registry.
- Public About and Contacts pages.

### Changed

- Integrated physical equipment receipt with initial
  activity registration and history tracking.
- Refactored the equipment inspection architecture to associate activities with laboratory stays.
- Separated physical equipment location from technical equipment status.
- Updated inspection services, forms, views, selectors, and templates to support the laboratory stay architecture.
- Updated inspection lifecycle operations to use transactional locking of related records.
- Restricted activity registration to equipment with an open laboratory stay and no existing unfinished activity.
- Updated activity availability checks throughout the equipment registry, equipment details, and customer site pages.
- Changed employee availability to depend on actively running activities.
- Released assigned employees when an activity is interrupted, completed, or cancelled.
- Allowed employee reassignment while an activity is pending or interrupted.
- Reset the activity start timestamp when an interrupted activity is resumed.
- Calculated inspection validity using the equipment-specific interval and the local completion date of a successful qualifying inspection.
- Preserved historical validity when an inspection fails, a repair is completed, or an activity is cancelled.
- Made the relationship between `Employee` and `Person` mandatory.
- Updated employee creation, editing, and account linking to use shared personal records.
- Migrated the development database from SQLite to PostgreSQL.
- Established a revised development migration baseline.
- Improved frontend asset organization and reusable interface components.
- Updated registration and profile screens.
- Improved project documentation and inspection lifecycle descriptions.

### Removed

- Direct equipment reference from the `Inspection` model, replaced by the laboratory stay relationship.
- Physical receipt timestamp from the `Inspection` model, now maintained by `EquipmentLabStay`.
- Standalone calibration activity type; calibration is treated as part of an inspection.
- Duplicate stored employee name, phone, and email fields.
- Automatic profile creation through Django signals.
- Obsolete development migrations superseded by the revised migration baseline.
- Deprecated frontend stylesheets.

### Fixed

- Prevented duplicate physical receipt of equipment with an existing open laboratory stay.
- Prevented registration of repair activities without a repair description.
- Prevented the registration of activities against closed laboratory stays.
- Prevented multiple unfinished activities for the same equipment through the activity registration service.
- Prevented the New activity action from appearing when an unfinished activity already exists.
- Prevented direct access to the activity creation form when equipment is outside the laboratory or already has an unfinished activity.
- Preserved inspection validity across equipment handover and subsequent laboratory stays.
- Restored the previous technical equipment status when an activity is cancelled.
- Corrected employee linking behavior when names, phone numbers, or both require conflict resolution.
- Improved case-insensitive employee searching for Cyrillic text in the earlier SQLite implementation.
- Corrected navigation behavior when users can perform an operation but cannot access its usual destination.

### Security

- Introduced the dedicated `equipment.receive_equipment permission for laboratory intake operations.
- Centralized route-level permission checks across navigation, views, middleware, and templates.
- Introduced separate permissions for inspection creation, assignment, start, interruption, completion, cancellation, and access to all inspections.
- Restricted inspection access to assigned employees unless broader access is explicitly granted.
- Restricted application access according to registration approval, email verification, profile completion, and employee approval status.
- Allowed authorized operators to perform inspection operations on behalf of employees without user accounts.
- Restricted modification of company and system settings to users with the appropriate permissions.

### Migration Notes

- Migration `equipment.0003` introduces the custom laboratory intake permission.
- Existing Operator groups must be granted `equipment.receive_equipment` through Django administration.
- The revised development migration baseline is not intended to be applied directly to databases using the retired migration history.
- The laboratory stay migration requires existing inspection records to be addressed before the new relationship becomes mandatory.
- Migration `inspections.0006` aborts when existing inspection records are detected, preventing unintended loss of inspection data.
- Existing databases require a verified backup and a reviewed migration procedure before upgrading.

## [1.0.0] - 2026-10-26

### Added

- First complete functional version of the application.
- Project documentation and application usage guides.

### Changed

- Consolidated the existing customer, employee, equipment, and inspection management functionality.
- Improved project documentation for the first major version.

## [0.3.0-interface] - 2026-10-25

### Added

- Shared application interface components.
- Search functionality across management views.
- Pagination for record lists.
- Slug-based URLs for application objects.

### Changed

- Improved consistency between application pages.
- Updated project documentation following the Python refactoring stage.

## [0.2.0-refactored] - 2026-10-24

### Added

- Reusable form and view components.
- Shared model behavior and supporting abstractions.

### Changed

- Refactored common forms, views, and model logic.
- Reduced duplication across application modules.
- Improved code organization and maintainability.

## [0.1.0-functional] - 2026-10-23

### Added

- Initial Django project structure and core application models.
- Company and system settings.
- Customer, customer site, and contact management.
- Employee registry, specialties, and employee history.
- Equipment registry and equipment status history.
- Equipment type management.
- Inspection and repair workflows.
- Employee assignment to activities.
- Activity start, completion, and cancellation.
- Equipment technical status transitions.
- Application navigation and management interfaces.

---

## Version Links

[Unreleased]: https://github.com/SNikolov100/control-measurements/compare/v1.0.0...feature/rest-api
[1.0.0]: https://github.com/SNikolov100/control-measurements/compare/v0.3.0-interface...v1.0.0
[0.3.0-interface]: https://github.com/SNikolov100/control-measurements/compare/v0.2.0-refactored...v0.3.0-interface
[0.2.0-refactored]: https://github.com/SNikolov100/control-measurements/compare/v0.1.0-functional...v0.2.0-refactored
[0.1.0-functional]: https://github.com/SNikolov100/control-measurements/tree/v0.1.0-functional