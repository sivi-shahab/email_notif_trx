import os
import re
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

class EmailConfig(BaseModel):
    username: str
    password: str
    smtp_host: str
    smtp_port: int
    sender_email: str
    receiver_email: list[str]
    cc_email: list[str]

class APIConfig(BaseModel):
    emx_url: str
    openapi_url: str
    openapi_access_token_url: str
    openapi_client_id: str
    openapi_client_secret: str
    openapi_x_partner_id: str
    openapi_channel_id: str
    openapi_x_external_id: str
    openapi_host_security: str
    openapi_public_key: str

class AppConfig(BaseModel):
    name: str
    environment: str = Field(default="development")
    email: EmailConfig
    api: APIConfig

class Config:
    def __init__(self, config_path: str = "config/application.yaml"):
        self.config_path = Path(config_path)
        self._config: Optional[AppConfig] = None
        self.load()

    def _replace_env_vars(self, value):
        """Replace ${VAR_NAME:default} with environment variable"""
        if isinstance(value, str):
            pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'

            def replacer(match):
                var_name = match.group(1)
                default_value = match.group(2)
                env_value = os.getenv(var_name)

                if env_value is None:
                    if default_value is not None:
                        return default_value
                    raise ValueError(f"Environment variable {var_name} not found")

                return env_value

            return re.sub(pattern, replacer, value)

        elif isinstance(value, dict):
            return {k: self._replace_env_vars(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [self._replace_env_vars(item) for item in value]
        else:
            return value

    def load(self):
        """Load config from YAML and replace env vars"""
        with open(self.config_path, "r") as f:
            yaml_config = yaml.safe_load(f)

        yaml_config = self._replace_env_vars(yaml_config)
        self._config = AppConfig(**yaml_config)

    @property
    def app(self) -> AppConfig:
        return self._config

    @property
    def email(self) -> EmailConfig:
        return self._config.email

    @property
    def api(self) -> APIConfig:
        return self._config.api

config = Config()


def load_config(config_path: str = "config/application.yaml") -> dict:
    """
    Load configuration as dictionary.
    
    Args:
        config_path: Path to config file
        
    Returns:
        Configuration dictionary
    """
    cfg = Config(config_path)
    return cfg.app.model_dump()
