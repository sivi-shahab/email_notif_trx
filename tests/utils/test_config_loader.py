"""
Tests for config_loader.py module
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest
import yaml

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from utils.config_loader import Config, EmailConfig, APIConfig, AppConfig


class TestEmailConfig:
    """Tests for EmailConfig Pydantic model"""

    def test_email_config_valid(self):
        """Test creating valid EmailConfig"""
        config = EmailConfig(
            username="test@example.com",
            password="secret123",
            smtp_host="smtp.example.com",
            smtp_port=587,
            sender_email=["sender@example.com"],
            receiver_email=["receiver@example.com"],
            cc_email=["cc@example.com"]
        )
        assert config.username == "test@example.com"
        assert config.password == "secret123"
        assert config.smtp_host == "smtp.example.com"
        assert config.smtp_port == 587
        assert config.sender_email == ["sender@example.com"]
        assert config.receiver_email == ["receiver@example.com"]
        assert config.cc_email == ["cc@example.com"]

    def test_email_config_multiple_senders(self):
        """Test EmailConfig with multiple sender emails"""
        config = EmailConfig(
            username="test@example.com",
            password="secret123",
            smtp_host="smtp.example.com",
            smtp_port=587,
            sender_email=["sender1@example.com", "sender2@example.com"],
            receiver_email=["receiver@example.com"],
            cc_email=["cc@example.com"]
        )
        assert len(config.sender_email) == 2
        assert "sender1@example.com" in config.sender_email
        assert "sender2@example.com" in config.sender_email

    def test_email_config_empty_lists(self):
        """Test EmailConfig with empty email lists"""
        config = EmailConfig(
            username="test@example.com",
            password="secret123",
            smtp_host="smtp.example.com",
            smtp_port=587,
            sender_email=[],
            receiver_email=[],
            cc_email=[]
        )
        assert config.sender_email == []
        assert config.receiver_email == []
        assert config.cc_email == []

    def test_email_config_missing_required_field(self):
        """Test that EmailConfig raises error for missing required fields"""
        with pytest.raises(Exception):  # Pydantic validation error
            EmailConfig(
                username="test@example.com",
                # Missing password
                smtp_host="smtp.example.com",
                smtp_port=587,
                sender_email=["sender@example.com"],
                receiver_email=["receiver@example.com"],
                cc_email=["cc@example.com"]
            )


class TestAPIConfig:
    """Tests for APIConfig Pydantic model"""

    def test_api_config_valid(self):
        """Test creating valid APIConfig"""
        config = APIConfig(
            emx_url="https://emx.example.com",
            openapi_url="https://api.example.com",
            openapi_access_token_url="https://api.example.com/token",
            openapi_client_id="client_id",
            openapi_client_secret="client_secret",
            openapi_x_partner_id="partner_id",
            openapi_channel_id="channel_id",
            openapi_x_external_id="external_id",
            openapi_host_security="https://security.example.com",
            openapi_public_key="public_key_content"
        )
        assert config.emx_url == "https://emx.example.com"
        assert config.openapi_url == "https://api.example.com"
        assert config.openapi_access_token_url == "https://api.example.com/token"
        assert config.openapi_client_id == "client_id"
        assert config.openapi_client_secret == "client_secret"
        assert config.openapi_x_partner_id == "partner_id"
        assert config.openapi_channel_id == "channel_id"
        assert config.openapi_x_external_id == "external_id"
        assert config.openapi_host_security == "https://security.example.com"
        assert config.openapi_public_key == "public_key_content"

    def test_api_config_local_urls(self):
        """Test APIConfig with localhost URLs"""
        config = APIConfig(
            emx_url="http://localhost:8080",
            openapi_url="http://localhost:3000",
            openapi_access_token_url="http://localhost:3000/token",
            openapi_client_id="client_id",
            openapi_client_secret="client_secret",
            openapi_x_partner_id="partner_id",
            openapi_channel_id="channel_id",
            openapi_x_external_id="external_id",
            openapi_host_security="http://localhost:8080",
            openapi_public_key="public_key"
        )
        assert "localhost" in config.emx_url
        assert "localhost" in config.openapi_url


class TestAppConfig:
    """Tests for AppConfig Pydantic model"""

    def test_app_config_valid(self):
        """Test creating valid AppConfig"""
        email_config = EmailConfig(
            username="test@example.com",
            password="secret",
            smtp_host="smtp.example.com",
            smtp_port=587,
            sender_email=["sender@example.com"],
            receiver_email=["receiver@example.com"],
            cc_email=["cc@example.com"]
        )
        api_config = APIConfig(
            emx_url="https://emx.example.com",
            openapi_url="https://api.example.com",
            openapi_access_token_url="https://api.example.com/token",
            openapi_client_id="client_id",
            openapi_client_secret="client_secret",
            openapi_x_partner_id="partner_id",
            openapi_channel_id="channel_id",
            openapi_x_external_id="external_id",
            openapi_host_security="https://security.example.com",
            openapi_public_key="public_key"
        )
        config = AppConfig(
            name="Test App",
            environment="production",
            email=email_config,
            api=api_config
        )
        assert config.name == "Test App"
        assert config.environment == "production"
        assert config.email == email_config
        assert config.api == api_config

    def test_app_config_default_environment(self):
        """Test that AppConfig defaults to 'development' for environment"""
        email_config = EmailConfig(
            username="test@example.com",
            password="secret",
            smtp_host="smtp.example.com",
            smtp_port=587,
            sender_email=["sender@example.com"],
            receiver_email=["receiver@example.com"],
            cc_email=["cc@example.com"]
        )
        api_config = APIConfig(
            emx_url="https://emx.example.com",
            openapi_url="https://api.example.com",
            openapi_access_token_url="https://api.example.com/token",
            openapi_client_id="client_id",
            openapi_client_secret="client_secret",
            openapi_x_partner_id="partner_id",
            openapi_channel_id="channel_id",
            openapi_x_external_id="external_id",
            openapi_host_security="https://security.example.com",
            openapi_public_key="public_key"
        )
        config = AppConfig(
            name="Test App",
            email=email_config,
            api=api_config
        )
        assert config.environment == "development"


class TestConfigReplaceEnvVars:
    """Tests for Config._replace_env_vars method"""

    def test_replace_env_vars_simple(self):
        """Test replacing simple environment variable"""
        os.environ['TEST_VAR'] = 'test_value'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${TEST_VAR}')
            assert result == 'test_value'
        finally:
            del os.environ['TEST_VAR']

    def test_replace_env_vars_with_default(self):
        """Test replacing environment variable with default value"""
        os.environ['TEST_VAR'] = 'test_value'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${NONEXISTENT_VAR:default_value}')
            assert result == 'default_value'
        finally:
            if 'TEST_VAR' in os.environ:
                del os.environ['TEST_VAR']

    def test_replace_env_vars_existing_var_ignores_default(self):
        """Test that existing environment variable ignores default value"""
        os.environ['TEST_VAR'] = 'actual_value'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${TEST_VAR:default_value}')
            assert result == 'actual_value'
        finally:
            del os.environ['TEST_VAR']

    def test_replace_env_vars_in_string(self):
        """Test replacing environment variable within a string"""
        os.environ['DB_NAME'] = 'mydb'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('postgres://${DB_NAME}/test')
            assert result == 'postgres://mydb/test'
        finally:
            del os.environ['DB_NAME']

    def test_replace_env_vars_multiple(self):
        """Test replacing multiple environment variables in string"""
        os.environ['USER'] = 'admin'
        os.environ['PASS'] = 'secret'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${USER}:${PASS}')
            assert result == 'admin:secret'
        finally:
            del os.environ['USER']
            del os.environ['PASS']

    def test_replace_env_vars_dict(self):
        """Test replacing environment variables in dictionary"""
        os.environ['HOST'] = 'localhost'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars({
                'host': '${HOST}',
                'port': 8080
            })
            assert result['host'] == 'localhost'
            assert result['port'] == 8080
        finally:
            del os.environ['HOST']

    def test_replace_env_vars_nested_dict(self):
        """Test replacing environment variables in nested dictionary"""
        os.environ['DB_HOST'] = 'db.example.com'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars({
                'database': {
                    'host': '${DB_HOST}',
                    'port': 5432
                }
            })
            assert result['database']['host'] == 'db.example.com'
            assert result['database']['port'] == 5432
        finally:
            del os.environ['DB_HOST']

    def test_replace_env_vars_list(self):
        """Test replacing environment variables in list"""
        os.environ['EMAIL1'] = 'user1@example.com'
        os.environ['EMAIL2'] = 'user2@example.com'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars(['${EMAIL1}', '${EMAIL2}'])
            assert result == ['user1@example.com', 'user2@example.com']
        finally:
            del os.environ['EMAIL1']
            del os.environ['EMAIL2']

    def test_replace_env_vars_mixed(self):
        """Test replacing environment variables in mixed structure"""
        os.environ['API_KEY'] = 'secret_key'
        os.environ['PORT'] = '8080'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars({
                'api': {
                    'key': '${API_KEY}',
                    'endpoints': ['http://localhost:${PORT}']
                },
                'enabled': True
            })
            assert result['api']['key'] == 'secret_key'
            assert result['api']['endpoints'][0] == 'http://localhost:8080'
            assert result['enabled'] is True
        finally:
            del os.environ['API_KEY']
            del os.environ['PORT']

    def test_replace_env_vars_missing_var_no_default(self):
        """Test that missing environment variable without default raises ValueError"""
        config = Config.__new__(Config)
        with pytest.raises(ValueError, match="Environment variable MISSING_VAR not found"):
            config._replace_env_vars('${MISSING_VAR}')

    def test_replace_env_vars_empty_string(self):
        """Test replacing with empty string"""
        config = Config.__new__(Config)
        result = config._replace_env_vars('')
        assert result == ''

    def test_replace_env_vars_no_placeholders(self):
        """Test that string without placeholders is returned as-is"""
        config = Config.__new__(Config)
        result = config._replace_env_vars('plain text without placeholders')
        assert result == 'plain text without placeholders'

    def test_replace_env_vars_number(self):
        """Test that numbers are returned as-is"""
        config = Config.__new__(Config)
        result = config._replace_env_vars(12345)
        assert result == 12345

    def test_replace_env_vars_boolean(self):
        """Test that booleans are returned as-is"""
        config = Config.__new__(Config)
        result = config._replace_env_vars(True)
        assert result is True

    def test_replace_env_vars_none(self):
        """Test that None is returned as-is"""
        config = Config.__new__(Config)
        result = config._replace_env_vars(None)
        assert result is None


class TestConfigLoad:
    """Tests for Config.load method"""

    def test_load_valid_yaml(self):
        """Test loading config from valid YAML file"""
        yaml_content = {
            'name': 'Test App',
            'environment': 'production',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            assert isinstance(config._config, AppConfig)
            assert config._config.name == 'Test App'
            assert config._config.environment == 'production'
        finally:
            os.unlink(temp_path)

    def test_load_with_env_vars(self):
        """Test loading config with environment variables"""
        os.environ['DB_HOST'] = 'db.example.com'
        os.environ['DB_PORT'] = '5432'

        yaml_content = {
            'name': 'Test App',
            'environment': 'production',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': '${DB_HOST}',  # Will be replaced
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': '${DB_PORT}',  # Will be replaced
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            assert config._config.api.openapi_client_id == 'db.example.com'
            assert config._config.api.openapi_channel_id == '5432'
        finally:
            os.unlink(temp_path)
            del os.environ['DB_HOST']
            del os.environ['DB_PORT']

    def test_load_invalid_yaml(self):
        """Test that loading invalid YAML raises error"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('invalid: yaml: content: [')
            temp_path = f.name

        try:
            with pytest.raises(Exception):
                Config(config_path=temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_missing_file(self):
        """Test that loading non-existent file raises error"""
        with pytest.raises(FileNotFoundError):
            Config(config_path='/nonexistent/path/config.yaml')


class TestConfigProperties:
    """Tests for Config property accessors"""

    def test_app_property(self):
        """Test accessing app property"""
        yaml_content = {
            'name': 'Test App',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            app_config = config.app
            assert isinstance(app_config, AppConfig)
            assert app_config.name == 'Test App'
            assert app_config.environment == 'development'  # Default
        finally:
            os.unlink(temp_path)

    def test_email_property(self):
        """Test accessing email property"""
        yaml_content = {
            'name': 'Test App',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            email_config = config.email
            assert isinstance(email_config, EmailConfig)
            assert email_config.username == 'test@example.com'
            assert email_config.smtp_host == 'smtp.example.com'
            assert email_config.smtp_port == 587
        finally:
            os.unlink(temp_path)

    def test_api_property(self):
        """Test accessing api property"""
        yaml_content = {
            'name': 'Test App',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)
            api_config = config.api
            assert isinstance(api_config, APIConfig)
            assert api_config.emx_url == 'https://emx.example.com'
            assert api_config.openapi_url == 'https://api.example.com'
            assert api_config.openapi_client_id == 'client_id'
        finally:
            os.unlink(temp_path)


class TestConfigIntegration:
    """Integration tests for Config class"""

    def test_full_config_workflow(self):
        """Test complete config loading workflow with environment variables"""
        os.environ['APP_ENV'] = 'production'
        os.environ['DB_HOST'] = 'prod-db.example.com'
        os.environ['API_SECRET'] = 'prod_secret_key'

        yaml_content = {
            'name': 'My App',
            'environment': '${APP_ENV:development}',
            'email': {
                'username': 'app@example.com',
                'password': 'email_password',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': '${DB_HOST:localhost}',
                'openapi_client_secret': '${API_SECRET}',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key_content'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)

            # Check app config
            assert config.app.name == 'My App'
            assert config.app.environment == 'production'

            # Check email config
            assert config.email.username == 'app@example.com'
            assert config.email.smtp_port == 587
            assert len(config.email.sender_email) == 1

            # Check API config
            assert config.api.emx_url == 'https://emx.example.com'
            assert config.api.openapi_client_id == 'prod-db.example.com'
            assert config.api.openapi_client_secret == 'prod_secret_key'
            assert config.api.openapi_public_key == 'public_key_content'

        finally:
            os.unlink(temp_path)
            del os.environ['APP_ENV']
            del os.environ['DB_HOST']
            del os.environ['API_SECRET']

    def test_config_reusability(self):
        """Test that config can be accessed multiple times"""
        yaml_content = {
            'name': 'Reusable App',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=temp_path)

            # Access multiple times
            app1 = config.app
            app2 = config.app
            assert app1 is app2

            email1 = config.email
            email2 = config.email
            assert email1 is email2

            api1 = config.api
            api2 = config.api
            assert api1 is api2

        finally:
            os.unlink(temp_path)

    def test_config_path_as_path_object(self):
        """Test that Config accepts Path object"""
        yaml_content = {
            'name': 'Path Test App',
            'email': {
                'username': 'test@example.com',
                'password': 'secret',
                'smtp_host': 'smtp.example.com',
                'smtp_port': 587,
                'sender_email': ['sender@example.com'],
                'receiver_email': ['receiver@example.com'],
                'cc_email': ['cc@example.com']
            },
            'api': {
                'emx_url': 'https://emx.example.com',
                'openapi_url': 'https://api.example.com',
                'openapi_access_token_url': 'https://api.example.com/token',
                'openapi_client_id': 'client_id',
                'openapi_client_secret': 'client_secret',
                'openapi_x_partner_id': 'partner_id',
                'openapi_channel_id': 'channel_id',
                'openapi_x_external_id': 'external_id',
                'openapi_host_security': 'https://security.example.com',
                'openapi_public_key': 'public_key'
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(yaml_content, f)
            temp_path = f.name

        try:
            config = Config(config_path=Path(temp_path))
            assert config.app.name == 'Path Test App'
        finally:
            os.unlink(temp_path)


class TestConfigEdgeCases:
    """Edge case tests for Config class"""

    def test_empty_env_var_default(self):
        """Test empty string as default value for env var"""
        os.environ.pop('NONEXISTENT', None)
        config = Config.__new__(Config)
        result = config._replace_env_vars('${NONEXISTENT:}')
        assert result == ''

    def test_special_chars_in_env_var_value(self):
        """Test environment variables with special characters"""
        os.environ['SPECIAL'] = 'test@#$%^&*()_+-=[]{}|;:\'",./<>?'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${SPECIAL}')
            assert result == 'test@#$%^&*()_+-=[]{}|;:\'",./<>?'
        finally:
            del os.environ['SPECIAL']

    def test_env_var_with_spaces_in_default(self):
        """Test default value with spaces"""
        config = Config.__new__(Config)
        result = config._replace_env_vars('${NONEXISTENT:default value with spaces}')
        assert result == 'default value with spaces'

    def test_multiple_env_vars_in_same_string(self):
        """Test multiple environment variables in the same string"""
        os.environ['PART1'] = 'Hello'
        os.environ['PART2'] = 'World'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${PART1} ${PART2}!')
            assert result == 'Hello World!'
        finally:
            del os.environ['PART1']
            del os.environ['PART2']

    def test_nested_env_vars_not_supported(self):
        """Test that nested environment variables are not expanded"""
        os.environ['OUTER'] = '${INNER}'
        os.environ['INNER'] = 'value'
        try:
            config = Config.__new__(Config)
            result = config._replace_env_vars('${OUTER}')
            # Should not expand ${INNER} inside ${OUTER}
            assert result == '${INNER}'
        finally:
            del os.environ['OUTER']
            del os.environ['INNER']

    def test_empty_list_replacement(self):
        """Test replacing env vars in empty list"""
        config = Config.__new__(Config)
        result = config._replace_env_vars([])
        assert result == []

    def test_empty_dict_replacement(self):
        """Test replacing env vars in empty dict"""
        config = Config.__new__(Config)
        result = config._replace_env_vars({})
        assert result == {}
