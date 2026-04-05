from cryptography.fernet import Fernet
import os

FERNET_KEY = os.getenv("FERNET_KEY").encode()
cipher = Fernet(FERNET_KEY)

def encrypt_value(value):
    if value is None:
        return ""
    return cipher.encrypt(str(value).encode()).decode()

def decrypt_value(value):
    return cipher.decrypt(value.encode()).decode()