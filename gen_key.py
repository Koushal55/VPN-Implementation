# gen_key.py
from cryptography.fernet import Fernet

if __name__ == "__main__":
    key = Fernet.generate_key()
    with open("key.key", "wb") as f:
        f.write(key)
    print("Generated key.key (store securely).")
