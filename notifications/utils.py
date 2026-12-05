from smtplib import SMTPException, SMTPResponseException, SMTPRecipientsRefused, SMTPServerDisconnected


def is_temporary_email_error(exc: Exception) -> bool:
    if isinstance(exc, SMTPResponseException):
        return 400 <= exc.smtp_code < 500

    if isinstance(exc, SMTPRecipientsRefused):
        return bool(exc.recipients) and all(400 <= code < 500 for code, _ in exc.recipients.values())

    if isinstance(exc, SMTPServerDisconnected):
        return True

    return isinstance(exc, OSError) and not isinstance(exc, SMTPException)