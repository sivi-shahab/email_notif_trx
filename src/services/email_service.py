import smtplib
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader
from loguru import logger

class EmailService:
    """Service untuk mengirim email notifikasi."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        from_email: str,
        template_dir: str = "templates"
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_email = from_email

        # Setup Jinja2 environment
        self.jinja_env = Environment(loader=FileSystemLoader(template_dir))

    def send_email(
        self,
        to_emails: List[str],
        subject: str,
        html_content: str,
        cc_emails: Optional[List[str]] = None,
        attachments: Optional[List[str]] = None
    ) -> bool:
        """
        Send email dengan HTML content.

        Args:
            to_emails: List of recipient email addresses
            subject: Email subject
            html_content: HTML content
            cc_emails: List of CC email addresses (optional)
            attachments: List of file paths to attach (optional)

        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.from_email
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = subject

            if cc_emails:
                msg['Cc'] = ', '.join(cc_emails)

            # Attach HTML content
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)

            # Add attachments if any
            if attachments:
                for file_path in attachments:
                    self._attach_file(msg, file_path)

            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)

                all_recipients = to_emails + (cc_emails or [])
                server.send_message(msg, self.from_email, all_recipients)

            logger.info(f"Email sent successfully to {to_emails}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}", exc_info=True)
            return False

    def _attach_file(self, msg: MIMEMultipart, file_path: str):
        """Attach file to email message."""
        try:
            path = Path(file_path)

            with open(path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())

            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename={path.name}'
            )
            msg.attach(part)

        except Exception as e:
            logger.error(f"Failed to attach file {file_path}: {e}")

    def send_failed_transaction_alert(
        self,
        channel: str,
        trx_type: str,
        transaction_data: Dict[str, Any],
        to_emails: List[str],
        cc_emails: Optional[List[str]] = None
    ) -> bool:
        """
        Send alert untuk transaksi gagal.

        Args:
            channel: Channel name (e.g., 'TIBS', 'EMX')
            trx_type: Transaction type (e.g., 'Valas', 'Transfer')
            transaction_data: Transaction details
            to_emails: Recipient email addresses
            cc_emails: CC email addresses (optional)
        """
        try:
            # Load template
            template = self.jinja_env.get_template('email_template.html')

            # Render HTML
            html_content = template.render(
                channel=channel,
                trx_type=trx_type,
                data=transaction_data
            )

            # Create subject
            subject = f"{channel} – Notifikasi Transfer {trx_type} Gagal"

            # Send email
            return self.send_email(
                to_emails=to_emails,
                subject=subject,
                html_content=html_content,
                cc_emails=cc_emails
            )

        except Exception as e:
            logger.error(f"Failed to send transaction alert: {e}", exc_info=True)
            return False

    def send_reconciliation_report(
        self,
        reconciliation_result: Dict[str, Any],
        to_emails: List[str],
        cc_emails: Optional[List[str]] = None,
        attachment_path: Optional[str] = None
    ) -> bool:
        """
        Send reconciliation report.

        Args:
            reconciliation_result: Result from ReconciliationService
            to_emails: Recipient email addresses
            cc_emails: CC email addresses (optional)
            attachment_path: Path to CSV/Excel report (optional)
        """
        try:
            # Load template
            template = self.jinja_env.get_template('reconciliation_report_template.html')

            # Prepare data
            summary = reconciliation_result.get('summary', {})
            period = reconciliation_result.get('period', {})

            # Render HTML
            html_content = template.render(
                summary=summary,
                period=period,
                results=reconciliation_result.get('results', []),
                timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )

            # Create subject
            subject = f"📊 Reconciliation Report - {period.get('start_date')} to {period.get('end_date')}"

            # Send email
            attachments = [attachment_path] if attachment_path else None

            return self.send_email(
                to_emails=to_emails,
                subject=subject,
                html_content=html_content,
                cc_emails=cc_emails,
                attachments=attachments
            )

        except Exception as e:
            logger.error(f"Failed to send reconciliation report: {e}", exc_info=True)
            return False

    def send_batch_alerts(
        self,
        alerts: List[Dict[str, Any]],
        to_emails: List[str],
        cc_emails: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send multiple transaction alerts in batch.

        Args:
            alerts: List of alert dictionaries with 'channel', 'trx_type', 'data'
            to_emails: Recipient email addresses
            cc_emails: CC email addresses (optional)

        Returns:
            Dictionary with success/failure counts
        """
        results = {
            "total": len(alerts),
            "success": 0,
            "failed": 0,
            "errors": []
        }

        for alert in alerts:
            try:
                success = self.send_failed_transaction_alert(
                    channel=alert['channel'],
                    trx_type=alert['trx_type'],
                    transaction_data=alert['data'],
                    to_emails=to_emails,
                    cc_emails=cc_emails
                )

                if success:
                    results["success"] += 1
                else:
                    results["failed"] += 1

            except Exception as e:
                results["failed"] += 1
                results["errors"].append(str(e))
                logger.error(f"Failed to send alert: {e}")

        logger.info(
            f"Batch email completed: {results['success']}/{results['total']} sent successfully"
        )

        return results
