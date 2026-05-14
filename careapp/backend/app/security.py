import hashlib
import hmac
import os


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    )
    return f"{digest.hex()}.{salt}"


def compare_password(supplied: str, stored: str) -> bool:
    try:
        hashed, salt = stored.split(".", 1)
    except ValueError:
        return False

    expected = bytes.fromhex(hashed)
    supplied_hash = hashlib.scrypt(
        supplied.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=16384,
        r=8,
        p=1,
        dklen=64,
    )
    return hmac.compare_digest(expected, supplied_hash)

