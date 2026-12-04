"""Email delivery backends for ticket confirmations."""

import smtplib
from email.message import EmailMessage


class ConsoleSender:
    """Print emails to the terminal during development."""

    def send(self, to, subject, body):
        print("\n--- Ticket Confirmation Email ---")
        print(f"To: {to}")
        print(f"Subject: {subject}")
        print(body)
        print("---------------------------------\n")


class FakeSender:
    """Record emails without sending them during tests."""

    def __init__(self):
        self.sent = []
        self.fail = False

    def send(self, to, subject, body):
        if self.fail:
            raise RuntimeError("Simulated email delivery failure")

        self.sent.append({
            "to": to,
            "subject": subject,
            "body": body
        })


class SMTPSender:
    """Send actual emails through an SMTP server."""

    def __init__(self, config):
        self.host = config["SMTP_HOST"]
        self.port = config["SMTP_PORT"]
        self.username = config["SMTP_USER"]
        self.password = config["SMTP_PASSWORD"]
        self.mail_from = config["MAIL_FROM"]

    def send(self, to, subject, body):
        message = EmailMessage()
        message["From"] = self.mail_from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)

        with smtplib.SMTP(
            self.host, self.port, timeout=10
        ) as server:
            server.starttls()

            if self.username:
                server.login(self.username, self.password)

            server.send_message(message)


def build_sender(app):
    """Select the email backend from application configuration."""

    backend = app.config["EMAIL_BACKEND"].lower()

    if backend == "console":
        return ConsoleSender()

    if backend == "fake":
        return FakeSender()

    if backend == "smtp":
        return SMTPSender(app.config)

    raise RuntimeError(f"Unknown email backend: {backend}")
