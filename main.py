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

# Print hasil
print(html)

# Atau save ke file untuk lihat di browser
with open('test_output.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("\n✅ Template berhasil di-render!")
print("📁 Lihat hasil di file: test_output.html")
