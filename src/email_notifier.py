import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, NOTIFICATION_EMAIL

class EmailNotifier:
    def __init__(self):
        self.smtp_server = SMTP_SERVER
        self.smtp_port = SMTP_PORT
        self.username = SMTP_USERNAME
        self.password = SMTP_PASSWORD
        self.from_email = SMTP_USERNAME
        self.to_email = NOTIFICATION_EMAIL

    def send_notification(self, subject, body):
        """Send an email notification."""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.from_email
            msg['To'] = self.to_email
            msg['Subject'] = subject

            msg.attach(MIMEText(body, 'plain'))

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)

            return True
        except Exception as e:
            print(f"Error sending email notification: {str(e)}")
            return False

    def send_success_notification(self, issue_key, pr_url):
        """Send a success notification for a completed fix."""
        subject = f"Success: Bug Fix for {issue_key}"
        body = f"""
        The bug fix for issue {issue_key} has been completed successfully.

        Pull Request URL: {pr_url}

        Please review the changes and merge if appropriate.
        """

        return self.send_notification(subject, body)

    def send_failure_notification(self, issue_key, error_message):
        """Send a failure notification when a fix cannot be completed."""
        subject = f"Failure: Bug Fix for {issue_key}"
        body = f"""
        The bug fix for issue {issue_key} has failed.

        Error: {error_message}

        Please review the issue manually.
        """

        return self.send_notification(subject, body)

    def send_analysis_notification(self, issue_key, analysis):
        """Send a notification with the AI analysis of the issue."""
        subject = f"Analysis: Issue {issue_key}"
        body = f"""
        AI Analysis for issue {issue_key}:

        {analysis}

        Please review the analysis and provide feedback if needed.
        """

        return self.send_notification(subject, body)