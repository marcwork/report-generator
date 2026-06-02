"""Email sender module with SMTP support and simulation mode."""

import logging
import os
import smtplib
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class EmailSender:
    """Send reports via email with SMTP or simulation mode."""

    def __init__(
        self,
        smtp_host: str = "smtp.gmail.com",
        smtp_port: int = 587,
        username: Optional[str] = None,
        password: Optional[str] = None,
        sender_email: Optional[str] = None,
        use_tls: bool = True,
        simulate: bool = True,
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username or os.environ.get("SMTP_USERNAME", "")
        self.password = password or os.environ.get("SMTP_PASSWORD", "")
        self.sender_email = sender_email or self.username or "reports@example.com"
        self.use_tls = use_tls
        self.simulate = simulate

        # Simulation log
        self.sent_log: List[Dict] = []

    def send_report(
        self,
        to_emails: List[str],
        subject: str,
        body: str,
        attachments: Optional[List[str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None,
        html_body: Optional[str] = None,
    ) -> Dict:
        """Send a report email with optional attachments."""
        msg = self._build_message(to_emails, subject, body, attachments, cc, bcc, html_body)
        result = {
            "to": to_emails,
            "cc": cc or [],
            "bcc": bcc or [],
            "subject": subject,
            "attachments": attachments or [],
            "timestamp": datetime.now().isoformat(),
            "simulated": self.simulate,
        }

        if self.simulate:
            result["status"] = "simulated"
            result["message"] = "Email simulated (not actually sent)"
            logger.info(f"[SIMULATE] Email to {to_emails}: {subject}")
            self._log_simulation(result)
        else:
            try:
                all_recipients = to_emails + (cc or []) + (bcc or [])
                self._send_smtp(msg, all_recipients)
                result["status"] = "sent"
                result["message"] = "Email sent successfully"
                logger.info(f"Email sent to {to_emails}: {subject}")
            except Exception as e:
                result["status"] = "failed"
                result["message"] = str(e)
                logger.error(f"Failed to send email: {e}")

        self.sent_log.append(result)
        return result

    def _build_message(
        self,
        to_emails: List[str],
        subject: str,
        body: str,
        attachments: Optional[List[str]],
        cc: Optional[List[str]],
        bcc: Optional[List[str]],
        html_body: Optional[str],
    ) -> MIMEMultipart:
        """Build MIME message."""
        msg = MIMEMultipart("mixed")
        msg["From"] = self.sender_email
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = subject

        if cc:
            msg["Cc"] = ", ".join(cc)

        # Attach body
        if html_body:
            alt = MIMEMultipart("alternative")
            alt.attach(MIMEText(body, "plain"))
            alt.attach(MIMEText(html_body, "html"))
            msg.attach(alt)
        else:
            msg.attach(MIMEText(body, "plain"))

        # Attach files
        if attachments:
            for filepath in attachments:
                path = Path(filepath)
                if not path.exists():
                    logger.warning(f"Attachment not found: {filepath}")
                    continue

                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename={path.name}",
                    )
                    msg.attach(part)

        return msg

    def _send_smtp(self, msg: MIMEMultipart, recipients: List[str]):
        """Send message via SMTP."""
        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            if self.use_tls:
                server.starttls()
            if self.username and self.password:
                server.login(self.username, self.password)
            server.send_message(msg, to_addrs=recipients)

    def _log_simulation(self, result: Dict):
        """Log simulation details to file."""
        log_dir = Path("output/email_logs")
        log_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"email_sim_{timestamp}.txt"

        with open(log_file, "w") as f:
            f.write("=" * 60 + "\n")
            f.write("SIMULATED EMAIL\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"From: {self.sender_email}\n")
            f.write(f"To: {', '.join(result['to'])}\n")
            if result["cc"]:
                f.write(f"CC: {', '.join(result['cc'])}\n")
            f.write(f"Subject: {result['subject']}\n")
            f.write(f"Timestamp: {result['timestamp']}\n")
            if result["attachments"]:
                f.write(f"Attachments: {', '.join(result['attachments'])}\n")
            f.write(f"\nStatus: {result['status']}\n")
        
        logger.info(f"Simulation log saved: {log_file}")

    def get_log(self) -> List[Dict]:
        """Return the send log."""
        return self.sent_log
