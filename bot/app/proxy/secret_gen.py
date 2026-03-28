import secrets


def generate_secret() -> str:
    """Generate a cryptographically secure 32-char hex secret (128 bits)."""
    return secrets.token_hex(16)
