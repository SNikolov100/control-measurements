# Changelog

Notable changes, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Account approval, email verification, shared personal records and employee linking.
- Equipment intake and handover, laboratory stays, inspection history and validity tracking.
- Laboratory dashboard, employee workload, customer deadline reminders and scheduled reports.
- Celery/Redis background email processing, Mailjet SMTP and Cloudinary image storage.
- REST API for equipment types and inspection operations, JWT authentication and Swagger.
- Maintenance mode, custom error pages, automated tests and production deployment configuration.
- First AWS cloud preview with Docker Compose, Gunicorn, Nginx, Secrets Manager and HTTPS (8 December 2026).

### Changed
- PostgreSQL replaces SQLite; revised migration baseline.
- Intake and handover are atomic per customer-site batch; equipment location is independent of technical status.
- Inspection validity is renewed only by successful qualifying inspections; repairs require reinspection.
- Default Employee and Operator permissions refined; notification processing moved outside HTTP requests.

### Fixed
- Duplicate open stays, invalid activity transitions, employee workload checks and permission handling.
- Improved validation, history preservation and retry handling for email delivery.

### Pending before release
- Image security review and update, cloud email/media checks and operational readiness tests.
- Verified database backup/restore and protected media before real operational data.

## [1.0.0] - 2026-10-26
- First functional development version and initial documentation.

## [0.3.0-interface] - 2026-10-25
- Shared interface, search, pagination and slug-based URLs.

## [0.2.0-refactored] - 2026-10-24
- Reusable model, form and view components; code organization improvements.

## [0.1.0-functional] - 2026-10-23
- Initial customer, employee, equipment and inspection management.

Existing version labels are retained as recorded in the previous changelog. The December cloud preview is not a new tagged release.

[Unreleased]: https://github.com/SNikolov100/control-measurements/compare/v1.0.0...main
[1.0.0]: https://github.com/SNikolov100/control-measurements/compare/v0.3.0-interface...v1.0.0
[0.3.0-interface]: https://github.com/SNikolov100/control-measurements/compare/v0.2.0-refactored...v0.3.0-interface
[0.2.0-refactored]: https://github.com/SNikolov100/control-measurements/compare/v0.1.0-functional...v0.2.0-refactored
[0.1.0-functional]: https://github.com/SNikolov100/control-measurements/tree/v0.1.0-functional
