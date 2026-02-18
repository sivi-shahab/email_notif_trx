# services/base_service.py
import base64
import json
import random
import time
from abc import ABC, abstractmethod
from collections import deque
from typing import Any, Deque, Dict, Optional

import requests
from loguru import logger

from utils.security_v4 import SecurityV4


class AuthRateLimiter:
    """Rate limiter for authentication requests"""

    def __init__(self, max_calls: int = 2, time_window: int = 60):
        """
        Args:
            max_calls: Maximum number of calls allowed
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.call_times: Deque[float] = deque(maxlen=max_calls)

    def can_call(self) -> bool:
        """
        Check if we can make a call without exceeding rate limit

        Returns:
            bool: True if call is allowed
        """
        now = time.time()

        # Remove old calls outside time window
        while self.call_times and (now - self.call_times[0]) > self.time_window:
            self.call_times.popleft()

        # Check if we're under limit
        return len(self.call_times) < self.max_calls

    def get_wait_time(self) -> float:
        """
        Get seconds to wait before next call is allowed

        Returns:
            float: Seconds to wait (0 if can call now)
        """
        if self.can_call():
            return 0

        # Calculate when oldest call will expire
        now = time.time()
        oldest_call = self.call_times[0]
        wait_time = self.time_window - (now - oldest_call)

        return max(0, wait_time)

    def record_call(self):
        """Record that a call was made"""
        self.call_times.append(time.time())

    def reset(self):
        """Reset rate limiter"""
        self.call_times.clear()


class TokenManager:
    """Manage access token without refresh token"""

    def __init__(self):
        self.access_token: Optional[str] = None
        self.token_type: str = "Bearer"
        self.expires_at: Optional[float] = None  # Unix timestamp
        self.scope: Optional[str] = None
        self.not_before_policy: int = 0

    def set_token(self, token_response: Dict[str, Any]):
        """
        Store token from OAuth2 response

        Args:
            token_response: Token response dict
        """
        self.access_token = token_response.get('access_token')
        self.token_type = token_response.get('token_type', 'Bearer')
        self.scope = token_response.get('scope')
        self.not_before_policy = token_response.get('not-before-policy', 0)

        # Calculate access token expiration time
        expires_in = token_response.get('expires_in', 300)
        self.expires_at = time.time() + expires_in

        logger.info(f"Token set - expires in {expires_in}s")

    def is_expired(self, buffer_seconds: int = 30) -> bool:
        """
        Check if access token is expired or about to expire

        Args:
            buffer_seconds: Re-authenticate this many seconds before actual expiry

        Returns:
            bool: True if token is expired or about to expire
        """
        if not self.access_token or not self.expires_at:
            return True

        # Add buffer to prevent using token that expires during request
        return time.time() >= (self.expires_at - buffer_seconds)

    def get_token(self) -> Optional[str]:
        """Get current access token"""
        return self.access_token

    def get_time_until_expiry(self) -> Optional[float]:
        """
        Get seconds until token expires

        Returns:
            float: Seconds until expiry, or None if no token
        """
        if not self.expires_at:
            return None

        remaining = self.expires_at - time.time()
        return max(0, remaining)

    def clear(self):
        """Clear stored token"""
        self.access_token = None
        self.expires_at = None
        logger.info("Token cleared")


class BaseAPIService(ABC):
    """Base class for secure API services with encryption"""

    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        public_key: str,
        channel_id: str,
        external_id: str,
        partner_id: str,
        host_security: str,
        timeout: int = 30,
        auth_rate_limit_max_calls: int = 2,
        auth_rate_limit_window: int = 60
    ):
        self.base_url = base_url.rstrip('/')
        self.client_id = client_id
        self.client_secret = client_secret
        self.public_key = public_key
        self.timeout = timeout
        self.token_manager = TokenManager()
        self.auth_rate_limiter = AuthRateLimiter(
            max_calls=auth_rate_limit_max_calls,
            time_window=auth_rate_limit_window
        )
        self.host_security = host_security
        self.partner_id = partner_id
        self.external_id = external_id
        self.channel_id = channel_id
        self.session = requests.Session()

    @abstractmethod
    def authenticate(self) -> Dict[str, Any]:
        """
        Authenticate and get access token
        Must be implemented by child classes

        Returns:
            dict: Token response containing access_token, expires_in, etc.
        """
        pass

    def _authenticate_with_rate_limit(self) -> Dict[str, Any]:
        """
        Authenticate with rate limiting

        Returns:
            dict: Token response

        Raises:
            RuntimeError: If rate limit exceeded
        """
        # Check rate limit
        if not self.auth_rate_limiter.can_call():
            wait_time = self.auth_rate_limiter.get_wait_time()
            logger.warning(
                f"Authentication rate limit reached. "
                f"Must wait {wait_time:.1f}s before next auth attempt."
            )

            # Wait if reasonable (less than 60 seconds)
            if wait_time <= 60:
                logger.info(f"Waiting {wait_time:.1f}s for rate limit...")
                time.sleep(wait_time + 0.5)  # Add 0.5s buffer
            else:
                raise RuntimeError(
                    f"Authentication rate limit exceeded. "
                    f"Please wait {wait_time:.1f}s before retrying."
                )

        # Make authentication request
        logger.info("Making authentication request...")
        token_response = self.authenticate()

        # Record the call for rate limiting
        self.auth_rate_limiter.record_call()

        return token_response

    def _ensure_authenticated(self):
        """Ensure access token exists and is valid"""
        if self.token_manager.is_expired():
            time_until_expiry = self.token_manager.get_time_until_expiry()

            if time_until_expiry is not None and time_until_expiry > 0:
                logger.info(
                    f"Token expires in {time_until_expiry:.1f}s (within buffer), "
                    f"re-authenticating..."
                )
            else:
                logger.info("Token expired or missing, authenticating...")

            token_response = self._authenticate_with_rate_limit()
            self.token_manager.set_token(token_response)

    def _prepare_secure_request(
        self,
        method: str,
        endpoint: str,
        payload: Optional[Dict[str, Any]] = None
    ) -> tuple[Dict[str, str], Optional[str], Optional[bytes]]:
        """
        Prepare secure request with encryption and signature

        Args:
            method: HTTP method
            endpoint: API endpoint path
            payload: Request payload dict

        Returns:
            tuple: (headers, encrypted_body, aes_key)
        """
        # Ensure authenticated
        self._ensure_authenticated()

        # Get current token
        access_token = self.token_manager.get_token()

        # Generate random AES key
        aes_key = SecurityV4.generate_random_aes_key(256)

        # Credential Key
        # Base64(RSA-OAEP(RandomAESKey,publicKey))
        # PENTING: Java spec encrypt Base64 STRING dari AES key, bukan raw bytes
        # Server akan RSA decrypt → dapat Base64 string → Base64 decode → raw AES key
        aes_key_b64 = base64.b64encode(aes_key).decode()
        logger.debug(f"[SIGNATURE DEBUG] aes_key_b64={aes_key_b64}")
        credential_key = SecurityV4.rsa_encrypt_oaep(
            aes_key_b64.encode('utf-8'),
            self.public_key,
            construct=True
        )
        
        logger.debug(f"[SIGNATURE DEBUG] credential_key_length={len(credential_key)}")
        try:
            base64.b64decode(credential_key, validate=True)
            logger.debug("[SIGNATURE DEBUG] credential_key Base64 valid")
        except Exception as e:
            logger.error(f"[SIGNATURE DEBUG] credential_key Base64 INVALID: {e}")


        # Prepare body
        if payload:
            body_json = json.dumps(payload, separators=(',', ':'))
            encrypted_body = SecurityV4.aes_gcm_encrypt(body_json, aes_key)
        else:
            body_json= ""
            encrypted_body = ""

        # Generate body hash
        # Hash dari plaintext JSON (sebelum encrypt) sesuai spec
        body_hash = SecurityV4.generate_sha256_hash(body_json or "")

        # Generate timestamp
        timestamp = SecurityV4.get_timestamp()

        # DEBUG: Log critical signature components
        logger.debug(f"[SIGNATURE DEBUG] method={method}")
        logger.debug(f"[SIGNATURE DEBUG] endpoint={endpoint}")
        logger.debug(f"[SIGNATURE DEBUG] body_json={body_json}")
        logger.debug(f"[SIGNATURE DEBUG] body_hash={body_hash}")
        logger.debug(f"[SIGNATURE DEBUG] timestamp={timestamp}")

        # Build string to sign
        # StringToSign = method + ":" + path + ":" + access_token + ":" + mdHex + ":" + timestamp
        string_to_sign = SecurityV4.build_string_to_sign(
            method,
            endpoint,
            access_token,
            body_hash,
            timestamp
        )

        logger.debug(f"[SIGNATURE DEBUG] string_to_sign={string_to_sign}")
        logger.debug(f"[SIGNATURE DEBUG] encrypted_body={encrypted_body}")
        logger.debug(f"[SIGNATURE DEBUG] encrypted_body_length={len(encrypted_body)}")
        logger.debug(f"[SIGNATURE DEBUG] payload_plaintext={body_json}")
        
        # Debug: Check for invalid characters in encrypted_body
        invalid_chars = []
        for i, char in enumerate(encrypted_body):
            if char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=":
                invalid_chars.append((i, char, ord(char)))
        if invalid_chars:
            logger.error(f"[SIGNATURE DEBUG] Invalid chars in encrypted_body: {invalid_chars}")
        else:
            logger.debug("[SIGNATURE DEBUG] All characters in encrypted_body are valid Base64")
        
        # Validate Base64 format
        try:
            base64.b64decode(encrypted_body, validate=True)
            logger.debug("[SIGNATURE DEBUG] encrypted_body Base64 valid")
        except Exception as e:
            logger.error(f"[SIGNATURE DEBUG] encrypted_body Base64 INVALID: {e}")

        # Generate signature
        # x-signature = Base64(HmacSHA512(stringToSign, Client Secret))
        signature = SecurityV4.generate_base64_hmac_sha512_signature(
            string_to_sign,
            self.client_secret
        )


        # Prepare headers
        # X-EXTERNAL-ID harus unik per hari (sesuai spec)
        # Format numeric seperti contoh: 41807553358950093184162180797837
        timestamp_ms = int(time.time() * 1000)
        random_suffix = random.randint(100000000000000000, 999999999999999999)
        external_id = f"{timestamp_ms}{random_suffix}"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-SIGNATURE': signature,
            'X-TIMESTAMP': timestamp,
            'X-PARTNER-ID': self.partner_id,
            'X-EXTERNAL-ID': external_id,
            'CLIENT-ID': self.client_id,
            'CHANNEL-ID': self.channel_id,
            'Host': self.host_security,
            'X-CREDENTIAL-KEY': credential_key,
            'Content-Type': 'application/json',
            'API-VERSION': 'v0.3'
        }

        logger.debug(f"[SIGNATURE DEBUG] external_id={external_id}")

        return headers, encrypted_body, aes_key

    def _make_request(
        self,
        method: str,
        endpoint: str,
        payload: Optional[Dict[str, Any]] = None,
        decrypt_response: bool = True,
        retry_on_401: bool = True
    ) -> Dict[str, Any]:
        """
        Make HTTP request with encryption

        Args:
            method: HTTP method
            endpoint: API endpoint path
            payload: Request payload
            decrypt_response: Whether to decrypt response
            retry_on_401: Whether to retry on 401 errors

        Returns:
            dict: Response data

        Raises:
            requests.exceptions.HTTPError: If request fails
            ValueError: If decryption fails
        """
        # Prepare secure request
        headers, encrypted_body, aes_key = self._prepare_secure_request(
            method, endpoint, payload
        )

        # Build full URL
        url = f"{self.base_url}{endpoint}"

        # Log request (without sensitive data)
        logger.info(f"{method} {url}")
        logger.debug(f"Headers: {self._sanitize_headers(headers)}")

        try:
            # Make request
            # Send encrypted body as raw string, not form data
            body_data = encrypted_body if payload else None
            
            logger.debug(f"[REQUEST DEBUG] body_data_type={type(body_data)}")
            logger.debug(f"[REQUEST DEBUG] body_data_length={len(body_data) if body_data else 0}")
            logger.debug(f"[REQUEST DEBUG] body_data_preview={body_data[:100] if body_data else None}")
            
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                data=encrypted_body,
                verify="bankmegalocal.crt"
            )

            # Log response
            logger.info(f"Response status: {response.status_code}")

            # Log response body for non-2xx responses (debug)
            if not response.ok:
                logger.error(
                    f"Response {response.status_code} | "
                    f"Body: {response.text[:2000]}"
                )

            # Handle 401 - token invalid, re-authenticate once
            if response.status_code == 401 and retry_on_401:
                logger.warning("Got 401, token might be invalid...")

                # Check if token just expired
                if self.token_manager.is_expired(buffer_seconds=0):
                    logger.info("Token is expired, re-authenticating...")
                    self.token_manager.clear()

                    # Re-authenticate and retry request
                    self._ensure_authenticated()

                    logger.info("Re-authenticated, retrying request...")
                    return self._make_request(
                        method, endpoint, payload, decrypt_response, retry_on_401=False
                    )
                else:
                    logger.error("Got 401 but token should be valid - check credentials")

            # Raise for HTTP errors
            response.raise_for_status()

            # Parse response
            response_data = response.json()

            # Decrypt response if needed
            if decrypt_response and aes_key:
                try:
                    decrypted = SecurityV4.aes_gcm_decrypt(
                        response_data,
                        aes_key
                    )
                    return json.loads(decrypted)
                except Exception as e:
                    logger.warning(f"Failed to decrypt response: {e}")
                    return response_data

            return response_data

        except requests.exceptions.Timeout:
            logger.error(f"Request timeout after {self.timeout}s")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            raise

    def _sanitize_headers(self, headers: Dict[str, str]) -> Dict[str, str]:
        """Remove sensitive data from headers for logging"""
        sanitized = headers.copy()
        sensitive_keys = ['Authorization', 'X-SIGNATURE', 'X-CREDENTIAL-KEY','X-EXTERNAL-ID']
        for key in sensitive_keys:
            if key in sanitized:
                sanitized[key] = '***REDACTED***'
        return sanitized

    def get(self, endpoint: str, decrypt_response: bool = True) -> Dict[str, Any]:
        """Make GET request"""
        return self._make_request('GET', endpoint, decrypt_response=decrypt_response)

    def post(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        decrypt_response: bool = True
    ) -> Dict[str, Any]:
        """Make POST request"""
        return self._make_request('POST', endpoint, payload, decrypt_response)

    def put(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        decrypt_response: bool = True
    ) -> Dict[str, Any]:
        """Make PUT request"""
        return self._make_request('PUT', endpoint, payload, decrypt_response)

    def delete(self, endpoint: str, decrypt_response: bool = True) -> Dict[str, Any]:
        """Make DELETE request"""
        return self._make_request('DELETE', endpoint, decrypt_response=decrypt_response)

    def get_token_info(self) -> Dict[str, Any]:
        """
        Get current token information

        Returns:
            dict: Token info including expiry time and rate limit status
        """
        import datetime

        info = {
            'has_token': self.token_manager.access_token is not None,
            'is_expired': self.token_manager.is_expired(),
            'token_type': self.token_manager.token_type,
            'scope': self.token_manager.scope,
            'not_before_policy': self.token_manager.not_before_policy,
            'auth_rate_limit': {
                'can_authenticate': self.auth_rate_limiter.can_call(),
                'wait_time_seconds': round(self.auth_rate_limiter.get_wait_time(), 2),
                'recent_auth_calls': len(self.auth_rate_limiter.call_times)
            }
        }

        if self.token_manager.expires_at:
            info['expires_at'] = datetime.datetime.fromtimestamp(
                self.token_manager.expires_at
            ).isoformat()

            time_remaining = self.token_manager.get_time_until_expiry()
            if time_remaining is not None:
                info['time_until_expiry_seconds'] = round(time_remaining, 2)

        return info
