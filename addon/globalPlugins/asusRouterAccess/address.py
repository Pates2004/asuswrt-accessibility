import ipaddress
import re
from urllib.parse import urlsplit


DEFAULT_ADDRESS = "http://192.168.50.1/"
DEFAULT_HOSTS = frozenset(("192.168.50.1", "asusrouter.com", "www.asusrouter.com"))
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def normalize_address(address):
    value = address.strip()
    if not value or any(character.isspace() or character in "\\*" for character in value):
        raise ValueError("Invalid router address")
    url = urlsplit(value if "://" in value else "http://" + value)
    if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
        raise ValueError("Invalid router URL")
    hostname = url.hostname.rstrip(".")
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        hostname = hostname.encode("idna").decode("ascii").lower()
        if len(hostname) > 253 or not all(HOST_LABEL.fullmatch(label) for label in hostname.split(".")):
            raise ValueError("Invalid hostname")
        host = hostname
    else:
        if "%" in hostname:
            raise ValueError("IPv6 zone IDs are unsupported")
        host = f"[{ip.compressed}]" if ip.version == 6 else ip.compressed
    default_port = 443 if url.scheme == "https" else 80
    port = url.port
    if port == 0:
        raise ValueError("Invalid port")
    if port is not None and port != default_port:
        host = f"{host}:{port}"
    return f"{url.scheme}://{host}/"


def is_router_document(url, configured_address):
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return False
    try:
        address = normalize_address(url)
        return address == configured_address or urlsplit(address).hostname in DEFAULT_HOSTS
    except (ValueError, UnicodeError):
        return False
