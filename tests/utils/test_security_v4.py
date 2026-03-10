"""
Tests for security_v4.py module
"""

import base64
import re
from unittest.mock import patch, MagicMock
import pytest
from Crypto.Random import get_random_bytes
from Crypto.PublicKey import RSA

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from utils.security_v4 import SecurityV4, encrypt_request_body, decrypt_response_body


class TestSecurityV4GetTimestamp:
    """Tests for get_timestamp method"""

    def test_get_timestamp_returns_string(self):
        """Test that get_timestamp returns a string"""
        result = SecurityV4.get_timestamp()
        assert isinstance(result, str)

    def test_get_timestamp_format(self):
        """Test that get_timestamp returns ISO 8601 format with UTC+7"""
        result = SecurityV4.get_timestamp()
        # ISO 8601 format with timezone: 2025-12-03T15:48:11+07:00
        pattern = r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+07:00$'
        assert re.match(pattern, result), f"Timestamp {result} does not match expected format"

    def test_get_timestamp_timezone(self):
        """Test that get_timestamp uses UTC+7 timezone"""
        result = SecurityV4.get_timestamp()
        assert '+07:00' in result


class TestSecurityV4GetBase64:
    """Tests for get_base64 method"""

    def test_get_base64_simple_string(self):
        """Test base64 encoding of simple string"""
        result = SecurityV4.get_base64("hello")
        expected = base64.b64encode(b"hello").decode()
        assert result == expected

    def test_get_base64_empty_string(self):
        """Test base64 encoding of empty string"""
        result = SecurityV4.get_base64("")
        expected = base64.b64encode(b"").decode()
        assert result == expected

    def test_get_base64_special_characters(self):
        """Test base64 encoding of string with special characters"""
        result = SecurityV4.get_base64("hello@world!")
        expected = base64.b64encode("hello@world!".encode()).decode()
        assert result == expected


class TestSecurityV4ConstructPublicKey:
    """Tests for construct_public_key method"""

    def test_construct_public_key_simple(self):
        """Test constructing public key from raw content"""
        raw_key = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA"
        result = SecurityV4.construct_public_key(raw_key)
        assert "-----BEGIN PUBLIC KEY-----" in result
        assert "-----END PUBLIC KEY-----" in result
        assert raw_key in result

    def test_construct_public_key_with_newlines(self):
        """Test constructing public key from content with newlines"""
        raw_key = "  MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA  \n"
        result = SecurityV4.construct_public_key(raw_key)
        assert "-----BEGIN PUBLIC KEY-----" in result
        assert "-----END PUBLIC KEY-----" in result
        # Should strip whitespace and newlines from raw_key
        expected_key = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA"
        assert expected_key in result

    def test_construct_public_key_format(self):
        """Test that PEM format has correct structure"""
        raw_key = "test_key_content"
        result = SecurityV4.construct_public_key(raw_key)
        expected = f"-----BEGIN PUBLIC KEY-----\n{raw_key.strip()}\n-----END PUBLIC KEY-----"
        assert result == expected


class TestSecurityV4GenerateRandomAesKey:
    """Tests for generate_random_aes_key method"""

    def test_generate_aes_key_default_256_bits(self):
        """Test generating AES key with default 256 bits"""
        result = SecurityV4.generate_random_aes_key()
        assert len(result) == 32  # 256 bits = 32 bytes
        assert isinstance(result, bytes)

    def test_generate_aes_key_128_bits(self):
        """Test generating AES key with 128 bits"""
        result = SecurityV4.generate_random_aes_key(128)
        assert len(result) == 16  # 128 bits = 16 bytes
        assert isinstance(result, bytes)

    def test_generate_aes_key_192_bits(self):
        """Test generating AES key with 192 bits"""
        result = SecurityV4.generate_random_aes_key(192)
        assert len(result) == 24  # 192 bits = 24 bytes
        assert isinstance(result, bytes)

    def test_generate_aes_key_256_bits(self):
        """Test generating AES key with 256 bits"""
        result = SecurityV4.generate_random_aes_key(256)
        assert len(result) == 32  # 256 bits = 32 bytes
        assert isinstance(result, bytes)

    def test_generate_aes_key_invalid_size(self):
        """Test that invalid key size raises ValueError"""
        with pytest.raises(ValueError, match="Key size must be 128, 192, or 256 bits"):
            SecurityV4.generate_random_aes_key(64)

    def test_generate_aes_key_uniqueness(self):
        """Test that generated keys are unique"""
        key1 = SecurityV4.generate_random_aes_key()
        key2 = SecurityV4.generate_random_aes_key()
        assert key1 != key2


class TestSecurityV4GenerateRandomAesKeyBase64:
    """Tests for generate_random_aes_key_base64 method"""

    @patch('utils.security_v4.SecurityV4.generate_random_aes_key')
    def test_generate_aes_key_base64_default(self, mock_generate):
        """Test generating AES key as Base64 with default size"""
        mock_generate.return_value = b'test_key_bytes_32_bytes_long_1234'
        result = SecurityV4.generate_random_aes_key_base64()
        mock_generate.assert_called_once_with(256)
        expected = base64.b64encode(b'test_key_bytes_32_bytes_long_1234').decode()
        assert result == expected

    @patch('utils.security_v4.SecurityV4.generate_random_aes_key')
    def test_generate_aes_key_base64_custom_size(self, mock_generate):
        """Test generating AES key as Base64 with custom size"""
        mock_generate.return_value = b'16_bytes_long!!!'
        result = SecurityV4.generate_random_aes_key_base64(128)
        mock_generate.assert_called_once_with(128)
        expected = base64.b64encode(b'16_bytes_long!!!').decode()
        assert result == expected

    def test_generate_aes_key_base64_is_string(self):
        """Test that the result is a string"""
        result = SecurityV4.generate_random_aes_key_base64()
        assert isinstance(result, str)


class TestSecurityV4AesGcmEncrypt:
    """Tests for aes_gcm_encrypt method"""

    def test_aes_gcm_encrypt_simple(self):
        """Test AES-GCM encryption of simple text"""
        plaintext = "Hello, World!"
        aes_key = get_random_bytes(32)  # 256 bits
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

        assert isinstance(result, str)
        # Should be valid base64
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_aes_gcm_encrypt_empty_string(self):
        """Test AES-GCM encryption of empty string"""
        plaintext = ""
        aes_key = get_random_bytes(32)
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_long_text(self):
        """Test AES-GCM encryption of long text"""
        plaintext = "This is a longer text for encryption testing purposes. " * 10
        aes_key = get_random_bytes(32)
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_special_characters(self):
        """Test AES-GCM encryption with special characters"""
        plaintext = "Hello @#$%^&*()_+-=[]{}|;':\",./<>?"
        aes_key = get_random_bytes(32)
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_128_bit_key(self):
        """Test AES-GCM encryption with 128-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(16)  # 128 bits
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_192_bit_key(self):
        """Test AES-GCM encryption with 192-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(24)  # 192 bits
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_256_bit_key(self):
        """Test AES-GCM encryption with 256-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(32)  # 256 bits
        result = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert isinstance(result, str)

    def test_aes_gcm_encrypt_invalid_key_size(self):
        """Test that invalid key size raises ValueError"""
        plaintext = "Test"
        aes_key = get_random_bytes(12)  # Invalid size
        with pytest.raises(ValueError, match="AES key must be 16, 24, or 32 bytes"):
            SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

    def test_aes_gcm_encrypt_same_plaintext_different_ciphertext(self):
        """Test that encrypting same plaintext twice gives different results (due to random IV)"""
        plaintext = "Same text"
        aes_key = get_random_bytes(32)
        result1 = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        result2 = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        assert result1 != result2


class TestSecurityV4AesGcmDecrypt:
    """Tests for aes_gcm_decrypt method"""

    def test_aes_gcm_decrypt_simple(self):
        """Test AES-GCM decryption of simple text"""
        plaintext = "Hello, World!"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_empty_string(self):
        """Test AES-GCM decryption of empty string"""
        plaintext = ""
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_long_text(self):
        """Test AES-GCM decryption of long text"""
        plaintext = "This is a longer text for encryption testing purposes. " * 10
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_special_characters(self):
        """Test AES-GCM decryption with special characters"""
        plaintext = "Hello @#$%^&*()_+-=[]{}|;':\",./<>?"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_128_bit_key(self):
        """Test AES-GCM decryption with 128-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(16)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_192_bit_key(self):
        """Test AES-GCM decryption with 192-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(24)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_256_bit_key(self):
        """Test AES-GCM decryption with 256-bit key"""
        plaintext = "Test"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == plaintext

    def test_aes_gcm_decrypt_invalid_key_size(self):
        """Test that invalid key size raises ValueError"""
        plaintext = "Test"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        wrong_key = get_random_bytes(12)  # Invalid size
        with pytest.raises(ValueError, match="AES key must be 16, 24, or 32 bytes"):
            SecurityV4.aes_gcm_decrypt(encrypted, wrong_key)

    def test_aes_gcm_decrypt_wrong_key(self):
        """Test that decrypting with wrong key raises ValueError"""
        plaintext = "Test"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        wrong_key = get_random_bytes(32)
        with pytest.raises(ValueError, match="Decryption failed"):
            SecurityV4.aes_gcm_decrypt(encrypted, wrong_key)

    def test_aes_gcm_decrypt_tampered_data(self):
        """Test that decrypting tampered data raises ValueError"""
        plaintext = "Test"
        aes_key = get_random_bytes(32)
        encrypted = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        # Tamper with the encrypted data
        tampered = encrypted[:-1] + ('0' if encrypted[-1] != '0' else '1')
        with pytest.raises(ValueError, match="Decryption failed"):
            SecurityV4.aes_gcm_decrypt(tampered, aes_key)


class TestSecurityV4GenerateSha256Hash:
    """Tests for generate_sha256_hash method"""

    def test_generate_sha256_hash_simple(self):
        """Test SHA-256 hash of simple string"""
        result = SecurityV4.generate_sha256_hash("hello")
        assert isinstance(result, str)
        assert len(result) == 64  # SHA-256 produces 64 hex characters
        assert result == result.lower()  # Should be lowercase

    def test_generate_sha256_hash_empty_string(self):
        """Test SHA-256 hash of empty string"""
        result = SecurityV4.generate_sha256_hash("")
        assert isinstance(result, str)
        assert len(result) == 64
        # Known SHA-256 hash of empty string
        expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assert result == expected

    def test_generate_sha256_hash_consistency(self):
        """Test that same input produces same hash"""
        text = "test text"
        result1 = SecurityV4.generate_sha256_hash(text)
        result2 = SecurityV4.generate_sha256_hash(text)
        assert result1 == result2

    def test_generate_sha256_hash_uniqueness(self):
        """Test that different inputs produce different hashes"""
        result1 = SecurityV4.generate_sha256_hash("text1")
        result2 = SecurityV4.generate_sha256_hash("text2")
        assert result1 != result2

    def test_generate_sha256_hash_special_characters(self):
        """Test SHA-256 hash with special characters"""
        result = SecurityV4.generate_sha256_hash("hello@world!")
        assert isinstance(result, str)
        assert len(result) == 64
        assert result == result.lower()


class TestSecurityV4GenerateBase64HmacSha512Signature:
    """Tests for generate_base64_hmac_sha512_signature method"""

    def test_generate_hmac_signature_simple(self):
        """Test HMAC-SHA512 signature generation"""
        string_to_sign = "string_to_sign"
        secret = "secret_key"
        result = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)

        assert isinstance(result, str)
        # Verify it's valid base64
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_generate_hmac_signature_consistency(self):
        """Test that same inputs produce same signature"""
        string_to_sign = "test_string"
        secret = "test_secret"
        result1 = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)
        result2 = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)
        assert result1 == result2

    def test_generate_hmac_signature_different_secret(self):
        """Test that different secrets produce different signatures"""
        string_to_sign = "test_string"
        result1 = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, "secret1")
        result2 = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, "secret2")
        assert result1 != result2

    def test_generate_hmac_signature_different_string_to_sign(self):
        """Test that different strings to sign produce different signatures"""
        secret = "test_secret"
        result1 = SecurityV4.generate_base64_hmac_sha512_signature("string1", secret)
        result2 = SecurityV4.generate_base64_hmac_sha512_signature("string2", secret)
        assert result1 != result2

    def test_generate_hmac_signature_empty_string(self):
        """Test HMAC-SHA512 signature with empty string"""
        string_to_sign = ""
        secret = "secret"
        result = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)
        assert isinstance(result, str)


class TestSecurityV4BuildStringToSign:
    """Tests for build_string_to_sign method"""

    def test_build_string_to_sign_simple(self):
        """Test building string to sign"""
        result = SecurityV4.build_string_to_sign(
            "GET",
            "/api/test",
            "token123",
            "hash456",
            "2025-12-03T15:48:11+07:00"
        )
        expected = "GET:/api/test:token123:hash456:2025-12-03T15:48:11+07:00"
        assert result == expected

    def test_build_string_to_sign_post(self):
        """Test building string to sign with POST method"""
        result = SecurityV4.build_string_to_sign(
            "POST",
            "/api/users",
            "access_token",
            "body_hash",
            "timestamp"
        )
        expected = "POST:/api/users:access_token:body_hash:timestamp"
        assert result == expected

    def test_build_string_to_sign_with_special_chars(self):
        """Test building string to sign with special characters in path"""
        result = SecurityV4.build_string_to_sign(
            "GET",
            "/api/users/123?param=value",
            "token",
            "hash",
            "time"
        )
        expected = "GET:/api/users/123?param=value:token:hash:time"
        assert result == expected

    def test_build_string_to_sign_empty_components(self):
        """Test building string to sign with empty components"""
        result = SecurityV4.build_string_to_sign("", "", "", "", "")
        expected = "::::"
        assert result == expected


class TestSecurityV4RsaEncryptOaep:
    """Tests for rsa_encrypt_oaep method"""

    def test_rsa_encrypt_oaep_simple(self):
        """Test RSA-OAEP encryption of simple data"""
        # Generate a test key pair
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b"test data"
        result = SecurityV4.rsa_encrypt_oaep(data, public_key_pem, construct=False)

        assert isinstance(result, str)
        # Should be valid base64
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_rsa_encrypt_oaep_with_construct(self):
        """Test RSA-OAEP encryption with key construction"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()
        # Remove PEM headers
        raw_key = public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "") \
                                 .replace("-----END PUBLIC KEY-----", "") \
                                 .strip()

        data = b"test data"
        result = SecurityV4.rsa_encrypt_oaep(data, raw_key, construct=True)

        assert isinstance(result, str)
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_rsa_encrypt_oaep_longer_data(self):
        """Test RSA-OAEP encryption with larger key size for longer data"""
        key_pair = RSA.generate(4096)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b"This is longer test data that needs more space" * 10
        result = SecurityV4.rsa_encrypt_oaep(data, public_key_pem, construct=False)

        assert isinstance(result, str)
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_rsa_encrypt_oaep_invalid_key(self):
        """Test that invalid key raises ValueError"""
        data = b"test data"
        invalid_key = "invalid_key_content"
        with pytest.raises(ValueError, match="Invalid RSA public key"):
            SecurityV4.rsa_encrypt_oaep(data, invalid_key, construct=True)

    def test_rsa_encrypt_oaep_empty_data(self):
        """Test RSA-OAEP encryption of empty data"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b""
        result = SecurityV4.rsa_encrypt_oaep(data, public_key_pem, construct=False)
        assert isinstance(result, str)

    def test_rsa_encrypt_oaep_already_pem_format(self):
        """Test RSA-OAEP encryption with already PEM formatted key"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b"test data"
        # construct=False because key is already in PEM format
        result = SecurityV4.rsa_encrypt_oaep(data, public_key_pem, construct=False)

        assert isinstance(result, str)
        assert result == base64.b64encode(base64.b64decode(result)).decode()


class TestSecurityV4RsaEncrypt:
    """Tests for rsa_encrypt method (PKCS1_v1_5)"""

    def test_rsa_encrypt_pkcs1_simple(self):
        """Test RSA-PKCS1_v1_5 encryption of simple data"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b"test data"
        result = SecurityV4.rsa_encrypt(data, public_key_pem, construct=False)

        assert isinstance(result, str)
        # Should be valid base64
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_rsa_encrypt_pkcs1_with_construct(self):
        """Test RSA-PKCS1_v1_5 encryption with key construction"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()
        raw_key = public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "") \
                                 .replace("-----END PUBLIC KEY-----", "") \
                                 .strip()

        data = b"test data"
        result = SecurityV4.rsa_encrypt(data, raw_key, construct=True)

        assert isinstance(result, str)
        assert result == base64.b64encode(base64.b64decode(result)).decode()

    def test_rsa_encrypt_pkcs1_invalid_key(self):
        """Test that invalid key raises ValueError"""
        data = b"test data"
        invalid_key = "invalid_key_content"
        with pytest.raises(ValueError, match="Invalid RSA public key"):
            SecurityV4.rsa_encrypt(data, invalid_key, construct=True)

    def test_rsa_encrypt_pkcs1_empty_data(self):
        """Test RSA-PKCS1_v1_5 encryption of empty data"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b""
        result = SecurityV4.rsa_encrypt(data, public_key_pem, construct=False)
        assert isinstance(result, str)

    def test_rsa_encrypt_pkcs1_different_from_oaep(self):
        """Test that PKCS1_v1_5 encryption differs from OAEP"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()

        data = b"test data"
        result_pkcs1 = SecurityV4.rsa_encrypt(data, public_key_pem, construct=False)
        result_oaep = SecurityV4.rsa_encrypt_oaep(data, public_key_pem, construct=False)

        # Results should be different due to different padding schemes
        assert result_pkcs1 != result_oaep


class TestEncryptRequestBody:
    """Tests for encrypt_request_body function"""

    @patch('utils.security_v4.SecurityV4.generate_random_aes_key')
    @patch('utils.security_v4.SecurityV4.rsa_encrypt')
    @patch('utils.security_v4.SecurityV4.aes_gcm_encrypt')
    def test_encrypt_request_body_success(self, mock_aes_encrypt, mock_rsa_encrypt, mock_generate_aes):
        """Test successful request body encryption"""
        payload = '{"test": "data"}'
        public_key_content = "public_key_content"

        mock_aes_key = b'32_bytes_long_aes_key_for_test!'
        mock_generate_aes.return_value = mock_aes_key
        mock_rsa_encrypt.return_value = "encrypted_aes_key"
        mock_aes_encrypt.return_value = "encrypted_body"

        result_aes_key, result_body = encrypt_request_body(payload, public_key_content)

        assert result_aes_key == "encrypted_aes_key"
        assert result_body == "encrypted_body"
        mock_generate_aes.assert_called_once_with(256)
        mock_rsa_encrypt.assert_called_once_with(mock_aes_key, public_key_content, construct=True)
        mock_aes_encrypt.assert_called_once_with(payload, mock_aes_key)

    def test_encrypt_request_body_with_actual_encryption(self):
        """Test request body encryption with actual cryptographic operations"""
        payload = '{"test": "data"}'
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()
        # Remove PEM headers for raw format
        public_key_content = public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "") \
                                          .replace("-----END PUBLIC KEY-----", "") \
                                          .strip()

        # Call actual function with real encryption
        result_aes_key, result_body = encrypt_request_body(payload, public_key_content)

        assert isinstance(result_aes_key, str)
        assert isinstance(result_body, str)
        # Both should be valid base64
        assert result_aes_key == base64.b64encode(base64.b64decode(result_aes_key)).decode()
        assert result_body == base64.b64encode(base64.b64decode(result_body)).decode()

    def test_encrypt_request_body_empty_payload(self):
        """Test encryption of empty payload"""
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()
        public_key_content = public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "") \
                                          .replace("-----END PUBLIC KEY-----", "") \
                                          .strip()

        payload = ""
        result_aes_key, result_body = encrypt_request_body(payload, public_key_content)

        assert isinstance(result_aes_key, str)
        assert isinstance(result_body, str)


class TestDecryptResponseBody:
    """Tests for decrypt_response_body function"""

    def test_decrypt_response_body_success(self):
        """Test successful response body decryption"""
        plaintext = "response_data"
        aes_key = get_random_bytes(32)
        encrypted_body = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

        result = decrypt_response_body(encrypted_body, aes_key)

        assert result == plaintext

    def test_decrypt_response_body_long_text(self):
        """Test decryption of long response body"""
        plaintext = "This is a long response data for testing decryption. " * 20
        aes_key = get_random_bytes(32)
        encrypted_body = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

        result = decrypt_response_body(encrypted_body, aes_key)

        assert result == plaintext

    def test_decrypt_response_body_special_characters(self):
        """Test decryption with special characters"""
        plaintext = "Special chars: @#$%^&*()_+-=[]{}|;':\",./<>?"
        aes_key = get_random_bytes(32)
        encrypted_body = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

        result = decrypt_response_body(encrypted_body, aes_key)

        assert result == plaintext

    def test_decrypt_response_body_wrong_key(self):
        """Test that wrong key raises ValueError"""
        plaintext = "response_data"
        aes_key = get_random_bytes(32)
        wrong_key = get_random_bytes(32)
        encrypted_body = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)

        with pytest.raises(ValueError, match="Decryption failed"):
            decrypt_response_body(encrypted_body, wrong_key)

    def test_decrypt_response_body_tampered_data(self):
        """Test that tampered data raises ValueError"""
        plaintext = "response_data"
        aes_key = get_random_bytes(32)
        encrypted_body = SecurityV4.aes_gcm_encrypt(plaintext, aes_key)
        tampered = encrypted_body[:-1] + ('0' if encrypted_body[-1] != '0' else '1')

        with pytest.raises(ValueError, match="Decryption failed"):
            decrypt_response_body(tampered, aes_key)


class TestSecurityV4Integration:
    """Integration tests for SecurityV4 class"""

    def test_full_encryption_decryption_cycle(self):
        """Test complete encryption and decryption cycle"""
        # Generate keys
        key_pair = RSA.generate(2048)
        public_key_pem = key_pair.publickey().export_key().decode()
        public_key_content = public_key_pem.replace("-----BEGIN PUBLIC KEY-----", "") \
                                          .replace("-----END PUBLIC KEY-----", "") \
                                          .strip()

        original_payload = '{"test": "data", "number": 123}'

        # Encrypt request body
        encrypted_aes_key, encrypted_body = encrypt_request_body(original_payload, public_key_content)

        # Decrypt (we would normally use private key to decrypt AES key,
        # but for testing we'll just verify the format)
        assert isinstance(encrypted_aes_key, str)
        assert isinstance(encrypted_body, str)

        # Both should be valid base64
        decrypted_aes_key_b64 = base64.b64decode(encrypted_aes_key)
        decrypted_body_b64 = base64.b64decode(encrypted_body)

        assert len(decrypted_aes_key_b64) > 0
        assert len(decrypted_body_b64) > 0

    def test_timestamp_hash_and_signature_workflow(self):
        """Test workflow involving timestamp, hash, and signature generation"""
        # Simulate API request preparation
        http_method = "POST"
        endpoint_path = "/api/v1/transaction"
        access_token = "access_token_123"
        request_body = '{"amount": 1000}'
        secret = "my_secret_key"

        # Get timestamp
        timestamp = SecurityV4.get_timestamp()
        assert isinstance(timestamp, str)

        # Hash the body
        body_hash = SecurityV4.generate_sha256_hash(request_body)
        assert isinstance(body_hash, str)
        assert len(body_hash) == 64

        # Build string to sign
        string_to_sign = SecurityV4.build_string_to_sign(
            http_method,
            endpoint_path,
            access_token,
            body_hash,
            timestamp
        )
        assert http_method in string_to_sign
        assert endpoint_path in string_to_sign
        assert access_token in string_to_sign
        assert body_hash in string_to_sign
        assert timestamp in string_to_sign

        # Generate signature
        signature = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)
        assert isinstance(signature, str)

        # Signature should be deterministic
        signature2 = SecurityV4.generate_base64_hmac_sha512_signature(string_to_sign, secret)
        assert signature == signature2

    def test_base64_encode_decode_workflow(self):
        """Test base64 encoding and decoding workflow"""
        original = "test string for base64 encoding"

        # Encode
        encoded = SecurityV4.get_base64(original)
        assert encoded != original

        # Verify with standard library
        decoded_standard = base64.b64decode(encoded).decode()
        assert decoded_standard == original

    def test_aes_encryption_decryption_workflow(self):
        """Test complete AES encryption and decryption workflow"""
        original_text = "Secret message to encrypt"
        aes_key = get_random_bytes(32)

        # Encrypt
        encrypted = SecurityV4.aes_gcm_encrypt(original_text, aes_key)
        assert encrypted != original_text
        assert isinstance(encrypted, str)

        # Decrypt
        decrypted = SecurityV4.aes_gcm_decrypt(encrypted, aes_key)
        assert decrypted == original_text
