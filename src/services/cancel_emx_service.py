# services/openapi_service.py
from typing import Any, Dict

import requests
from loguru import logger
from src.services.base_api_service import BaseAPIService

from src.utils.config_loader import config
from src.utils.security_v4 import SecurityV4


class CancelEMXService(BaseAPIService):
    """CalcelEMXService with secure communication"""

    def __init__(self):
        api_config = config.api

        super().__init__(
            base_url=api_config.openapi_url,
            client_id=api_config.openapi_client_id,
            client_secret=api_config.openapi_client_secret,
            public_key=api_config.openapi_public_key,
            external_id=api_config.openapi_x_external_id,
            partner_id=api_config.openapi_x_partner_id,
            host_security=api_config.openapi_host_security,
            channel_id=api_config.openapi_channel_id,
            timeout=30
        )

        self.access_token_url = api_config.openapi_access_token_url

        self.emx_url = api_config.emx_url

    def authenticate(self):
        """Authenticate with the API"""
        logger.info("Authenticating with OpenAPI...")

        try:
            auth_component = f"{self.client_id}:{self.client_secret}"
            auth_headers = {
                "Authorization": "Basic " + SecurityV4.get_base64(auth_component),
                'Content-Type': 'application/x-www-form-urlencoded',
                'Host': self.host_security
            }

            auth_data = {
                'grant_type': 'client_credentials',
            }

            url_auth = f"{self.base_url}{self.access_token_url}"
            # Make authentication request
            response = requests.post(
                url_auth,
                headers=auth_headers,
                data=auth_data,
                verify="bankmegalocal.crt"
            )

            response.raise_for_status()

            # Parse response
            token_data = response.json()

            if not token_data:
                raise ValueError("No token data in response")

            logger.info("Authentication successful")
            return token_data

        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            raise

    # Business Methods

    def update_emx_flag(
        self,
        fid:str,
        flag:str
    ) -> Dict[str, Any]:
        """
        Update EMX Flag

        Args:
            fid: Identifier transaksi (Fid pada TFxTradeRecord).
            flag: Nilai "0", "1", atau "2" sesuai mapping FFlag.

        Returns:
            dict: Transfer response
        """

        payload = {
            "fid": fid,
            "flag": flag
        }

        logger.info(f"Executing Update EMX Flag with FID: {fid}")

        return self.post(self.emx_url, payload)
