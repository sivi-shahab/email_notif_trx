# utils/security.py
import base64
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from Crypto.Cipher import AES, PKCS1_OAEP, PKCS1_v1_5
from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA
from Crypto.Random import get_random_bytes
from Crypto.Signature.pss import MGF1



class SecurityV4:
    """Utility class for cryptographic operations"""

    @staticmethod
    def get_timestamp() -> str:
        """
        Generate ISO 8601 timestamp with UTC+7 timezone

        Returns:
            str: Timestamp in format '2025-12-03T15:48:11+07:00'
        """
        tz = timezone(timedelta(hours=7))
        return datetime.now(tz).isoformat(timespec='seconds')

    @staticmethod
    def get_base64(content: str) -> str:
        """
        Encode string to base64

        Args:
            content: String to encode

        Returns:
            str: Base64 encoded string
        """
        return base64.b64encode(content.encode()).decode()

    @staticmethod
    def construct_public_key(key_content: str) -> str:
        """
        Construct PEM format public key from raw content

        Args:
            key_content: Raw public key content (without BEGIN/END headers)

        Returns:
            str: Complete PEM format public key
        """
        # Remove any whitespace/newlines
        key_content = key_content.strip()

        # Construct PEM format
        pem_key = f"-----BEGIN PUBLIC KEY-----\n{key_content}\n-----END PUBLIC KEY-----"

        return pem_key

    @staticmethod
    def generate_random_aes_key(key_size: int = 256) -> bytes:
        """
        Generate random AES key

        Args:
            key_size: Key size in bits (128, 192, or 256). Default 256.

        Returns:
            bytes: Random AES key

        Raises:
            ValueError: If key_size is not 128, 192, or 256
        """
        if key_size not in [128, 192, 256]:
            raise ValueError("Key size must be 128, 192, or 256 bits")

        key_size_bytes = key_size // 8
        return get_random_bytes(key_size_bytes)

    @staticmethod
    def generate_random_aes_key_base64(key_size: int = 256) -> str:
        """
        Generate random AES key and return as Base64 string

        Args:
            key_size: Key size in bits (128, 192, or 256). Default 256.

        Returns:
            str: Base64 encoded AES key
        """
        aes_key = SecurityV4.generate_random_aes_key(key_size)
        return base64.b64encode(aes_key).decode()

    @staticmethod
    def aes_gcm_encrypt(plaintext: str, aes_key: bytes) -> str:
        """
        AES-GCM encrypt with 12 bytes IV
        Output format: Base64([12 bytes AES IV][AES/GCM/NoPadding encrypted body])

        Args:
            plaintext: Text to encrypt
            aes_key: AES key (16, 24, or 32 bytes)

        Returns:
            str: Base64 encoded encrypted data with IV and tag

        Raises:
            ValueError: If AES key size is invalid
        """
        if len(aes_key) not in [16, 24, 32]:
            raise ValueError("AES key must be 16, 24, or 32 bytes")

        # Generate random 12 bytes IV for GCM
        iv = get_random_bytes(12)

        # Create AES-GCM cipher
        cipher = AES.new(aes_key, AES.MODE_GCM, nonce=iv)

        # Encrypt and get authentication tag
        ciphertext, tag = cipher.encrypt_and_digest(plaintext.encode('utf-8'))

        # Combine: [12 bytes IV] + [ciphertext] + [16 bytes tag]
        encrypted_data = iv + ciphertext + tag

        # Return Base64 (preserve newlines as shown in spec example)
        return base64.b64encode(encrypted_data).decode()

    @staticmethod
    def aes_gcm_decrypt(encrypted_b64: str, aes_key: bytes) -> str:
        """
        AES-GCM decrypt
        Input format: Base64([12 bytes IV][ciphertext][16 bytes tag])

        Args:
            encrypted_b64: Base64 encoded encrypted data
            aes_key: AES key (16, 24, or 32 bytes)

        Returns:
            str: Decrypted plaintext

        Raises:
            ValueError: If decryption fails or authentication fails
        """
        if len(aes_key) not in [16, 24, 32]:
            raise ValueError("AES key must be 16, 24, or 32 bytes")

        # Decode Base64
        encrypted_data = base64.b64decode(encrypted_b64)

        # Extract components
        iv = encrypted_data[:12]
        ciphertext = encrypted_data[12:-16]
        tag = encrypted_data[-16:]

        # Create cipher and decrypt
        cipher = AES.new(aes_key, AES.MODE_GCM, nonce=iv)

        try:
            plaintext = cipher.decrypt_and_verify(ciphertext, tag)
            return plaintext.decode('utf-8')
        except ValueError as e:
            raise ValueError(f"Decryption failed: {str(e)}")

    @staticmethod
    def generate_sha256_hash(text: str) -> str:
        """
        Generate SHA-256 hash (lowercase hex)

        Args:
            text: Text to hash

        Returns:
            str: Lowercase hexadecimal hash
        """
        return hashlib.sha256(text.encode('utf-8')).hexdigest().lower()

    @staticmethod
    def generate_base64_hmac_sha512_signature(string_to_sign: str, secret: str) -> str:
        """
        Generate HMAC-SHA512 signature and encode to Base64

        Args:
            string_to_sign: String to sign
            secret: Secret key for HMAC

        Returns:
            str: Base64 encoded HMAC signature
        """
        hmac_obj = hmac.new(
            secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            hashlib.sha512
        )

        return base64.b64encode(hmac_obj.digest()).decode()

    @staticmethod
    def build_string_to_sign(
        http_method: str,
        endpoint_path: str,
        access_token: str,
        body_hash: str,
        timestamp: str
    ) -> str:
        """
        Build string to sign for API signature
        Format: method:path:access_token:body_hash:timestamp

        Args:
            http_method: HTTP method (GET, POST, etc)
            endpoint_path: API endpoint path
            access_token: Access token
            body_hash: SHA-256 hash of request body
            timestamp: ISO 8601 timestamp

        Returns:
            str: String to sign
        """
        return f"{http_method}:{endpoint_path}:{access_token}:{body_hash}:{timestamp}"

    @staticmethod
    def rsa_encrypt_oaep(data: bytes, public_key_content: str, construct: bool = True) -> str:
        """
        RSA encrypt data with OAEP padding

        Args:
            data: Data to encrypt (bytes)
            public_key_content: RSA public key content (raw or PEM format)
            construct: If True, will construct PEM format from raw content

        Returns:
            str: Base64 encoded encrypted data

        Raises:
            ValueError: If public key is invalid
        """
        try:
            # Construct PEM format if needed
            if construct and not public_key_content.startswith('-----BEGIN'):
                public_key_pem = SecurityV4.construct_public_key(public_key_content)
            else:
                public_key_pem = public_key_content

            # Import RSA key
            public_key = RSA.import_key(public_key_pem)

            # Encrypt with OAEP (SHA-256 + MGF1 SHA-256)
            # Sesuai spesifikasi: RSA/ECB/OAEPWithSHA-256AndMGF1Padding
            cipher = PKCS1_OAEP.new(
                public_key,
                hashAlgo=SHA256,
                mgfunc=lambda x, y: MGF1(x, y, SHA256)
            )
            encrypted = cipher.encrypt(data)

            return base64.b64encode(encrypted).decode()

        except (ValueError, IndexError, TypeError) as e:
            raise ValueError(f"Invalid RSA public key: {str(e)}")

    @staticmethod
    def rsa_encrypt(data: bytes, public_key_content: str, construct: bool = True) -> str:
        """
        RSA encrypt data with PKCS1_v1_5 padding (legacy)
        For new implementations, use rsa_encrypt_oaep instead

        Args:
            data: Data to encrypt (bytes)
            public_key_content: RSA public key content (raw or PEM format)
            construct: If True, will construct PEM format from raw content

        Returns:
            str: Base64 encoded encrypted data

        Raises:
            ValueError: If public key is invalid
        """
        try:
            # Construct PEM format if needed
            if construct and not public_key_content.startswith('-----BEGIN'):
                public_key_pem = SecurityV4.construct_public_key(public_key_content)
            else:
                public_key_pem = public_key_content

            # Import RSA key
            public_key = RSA.import_key(public_key_pem)

            # Encrypt with PKCS1_v1_5
            cipher = PKCS1_v1_5.new(public_key)
            encrypted = cipher.encrypt(data)

            return base64.b64encode(encrypted).decode()

        except (ValueError, IndexError, TypeError) as e:
            raise ValueError(f"Invalid RSA public key: {str(e)}")

    @staticmethod
    def encrypt_request_body(payload: str, public_key_content: str) -> tuple[str, str, bytes]:
        """
        Encrypt request body with hybrid encryption (RSA-OAEP + AES-GCM)
        Sesuai Bank MEGA API Security Guides v4.0

        Args:
            payload: JSON string payload to encrypt
            public_key_content: RSA public key content (raw, will be constructed)

        Returns:
            tuple: (encrypted_aes_key_b64, encrypted_body_b64, aes_key)
                   aes_key dikembalikan untuk decrypt response nanti
        """
        # Generate random AES key
        aes_key = SecurityV4.generate_random_aes_key(256)

        # RSA-OAEP encrypt the AES key as Base64 string (sesuai Java spec)
        # Server expects Base64 string setelah RSA decrypt
        aes_key_b64 = base64.b64encode(aes_key).decode()
        encrypted_aes_key = SecurityV4.rsa_encrypt_oaep(
            aes_key_b64.encode('utf-8'), public_key_content, construct=True
        )

        # AES-GCM encrypt the payload
        encrypted_body = SecurityV4.aes_gcm_encrypt(payload, aes_key)

        return encrypted_aes_key, encrypted_body, aes_key

    @staticmethod
    def decrypt_response_body(encrypted_body_b64: str, aes_key: bytes) -> str:
        """
        Decrypt response body (AES/GCM/NoPadding)

        Args:
            encrypted_body_b64: Base64 encoded encrypted response
            aes_key: AES key used for encryption

        Returns:
            str: Decrypted JSON string
        """
        return SecurityV4.aes_gcm_decrypt(encrypted_body_b64, aes_key)
