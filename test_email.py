from pathlib import Path
from datetime import datetime

from src.services.email_service import EmailService
from src.utils.config_loader import config

from jinja2 import Environment, FileSystemLoader

# Setup Jinja2
env = Environment(loader=FileSystemLoader('templates'))
template = env.get_template('email_template.html')
# Data test
channel = "TIBS"
trx_type = "Valas"

data = {
    'Tanggal/Jam': '29-09-2025 14:30:00',
    'ID Transaksi': 'TX123456789',
    'Tanggal': '29-09-2025',
    'Currency': 'USD',
    'Amount': '1,000,000.00',
    'Status': 'Gagal',
    'Alasan': 'Gagal koneksi ke TIBS - Connection timeout',
    'Error Code': 'ERR_TIMEOUT_001'
}

# Render template
html = template.render(
    channel=channel,
    trx_type=trx_type,
    data=data
)

def main():
    config_ = config.email

    email = EmailService(
        smtp_host= config_.smtp_host,
        smtp_port= config_.smtp_port,
        smtp_user= config_.username,
        smtp_password= config_.password,
        from_email=config_.sender_email
    )
    email.send_email(
        to_emails= config_.receiver_email,
        subject= 'Test',
        html_content=html
    )


if __name__=='__main__':
    main()
