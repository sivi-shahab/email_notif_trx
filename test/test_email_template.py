import pytest
from jinja2 import Environment, FileSystemLoader

@pytest.fixture
def email_template():
    """Load email template"""
    env = Environment(loader=FileSystemLoader('templates'))
    return env.get_template('email_template.html')

@pytest.fixture
def sample_data():
    """Sample data untuk testing"""
    return {
        'channel': 'TIBS',
        'trx_type': 'Valas',
        'data': {
            'Tanggal/Jam': '29-09-2025 14:30:00',
            'ID Transaksi': 'TX123456789',
            'Currency': 'USD',
            'Amount': '1,000,000.00',
            'Alasan': 'Gagal koneksi ke TIBS'
        }
    }

def test_template_renders_successfully(email_template, sample_data):
    """Test template bisa di-render tanpa error"""
    html = email_template.render(**sample_data)
    assert html is not None
    assert len(html) > 0

def test_template_contains_channel(email_template, sample_data):
    """Test channel muncul di output"""
    html = email_template.render(**sample_data)
    assert 'TIBS' in html

def test_template_contains_trx_type(email_template, sample_data):
    """Test transaction type muncul di output"""
    html = email_template.render(**sample_data)
    assert 'Valas' in html

def test_template_contains_all_data_fields(email_template, sample_data):
    """Test semua field data muncul di output"""
    html = email_template.render(**sample_data)
    
    for label, value in sample_data['data'].items():
        assert label in html, f"Label '{label}' tidak ditemukan"
        assert str(value) in html, f"Value '{value}' tidak ditemukan"

def test_template_contains_bank_info(email_template, sample_data):
    """Test informasi bank muncul"""
    html = email_template.render(**sample_data)
    assert 'PT. Bank Mega, Tbk' in html
    assert 'Otoritas Jasa Keuangan' in html

def test_template_with_empty_data(email_template):
    """Test template dengan data kosong tidak error"""
    html = email_template.render(
        channel='TEST',
        trx_type='TEST',
        data={}
    )
    assert html is not None

def test_template_with_special_characters(email_template):
    """Test template handle special characters"""
    data = {
        'channel': 'TIBS & TEST',
        'trx_type': 'Valas <test>',
        'data': {
            'Alasan': 'Error: Connection "timeout" & retry failed'
        }
    }
    html = email_template.render(**data)
    assert 'TIBS &amp; TEST' in html or 'TIBS & TEST' in html

def test_template_grid_structure(email_template, sample_data):
    """Test struktur grid ada di HTML"""
    html = email_template.render(**sample_data)
    assert 'info-grid' in html
    assert 'info-label' in html
    assert 'info-colon' in html
    assert 'info-value' in html

def test_template_has_required_html_tags(email_template, sample_data):
    """Test HTML structure valid"""
    html = email_template.render(**sample_data)
    assert '<!DOCTYPE html>' in html
    assert '<html>' in html
    assert '<head>' in html
    assert '<body>' in html
    assert '</html>' in html

def test_template_css_exists(email_template, sample_data):
    """Test CSS styling ada"""
    html = email_template.render(**sample_data)
    assert '<style>' in html
    assert 'display: grid' in html
    assert 'grid-template-columns' in html