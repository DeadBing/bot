def generate_proxy_link(
    server_ip: str, port: int, secret: str, tls_domain: str
) -> str:
    """Generate a tg://proxy link in TLS (ee-prefix) mode."""
    domain_hex = tls_domain.encode("ascii").hex()
    full_secret = f"ee{secret}{domain_hex}"
    return f"tg://proxy?server={server_ip}&port={port}&secret={full_secret}"
