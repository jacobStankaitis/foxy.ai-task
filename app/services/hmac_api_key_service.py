import hmac
import hashlib
import base64
import os


class HMACAPIKeyService:
    def __init__(self, secret_key: str):
        """
        Initialize the API key service with a fixed secret key.
        Args:
            secret_key (str): The secret key used for HMAC signing.
        """
        self.secret_key = secret_key.encode()

    def generate_api_key(self) -> str:
        """
        Generate a unique API key using HMAC with a nonce.
        Returns:
            str: A unique API key (nonce + HMAC signature).
        """
        nonce = os.urandom(16)
        signature = hmac.new(self.secret_key, nonce, hashlib.sha256).digest()
        api_key = base64.urlsafe_b64encode(nonce + signature).decode()

        return api_key

    def validate_api_key(self, api_key: str) -> bool:
        """
        Validate an API key by checking its HMAC signature.
        Args:
            api_key (str): The API key to validate.
        Returns:
            bool: True if the API key is valid, False otherwise.
        """
        try:
            decoded_key = base64.urlsafe_b64decode(api_key.encode())

            nonce = decoded_key[:16]
            signature = decoded_key[16:]

            expected_signature = hmac.new(
                self.secret_key, nonce, hashlib.sha256
            ).digest()

            # Check if the recomputed signature matches the provided signature
            return hmac.compare_digest(expected_signature, signature)
        except Exception as e:
            # If decoding or validation fails, the key is invalid
            return False
