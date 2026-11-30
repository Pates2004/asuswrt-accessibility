import ipaddress
import re
from urllib.parse import urlsplit


DEFAULT_ADDRESS = "192.168.50.1"
DEFAULT_ADDRESSES = (DEFAULT_ADDRESS, "asusrouter.com")
DEFAULT_PORTS = {"http": 80, "https": 443}
PROTOCOL_MODES = ("both", "http", "https")
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def split_address(address):
    value = address.strip()
    if not value or value.endswith(":") or any(character.isspace() or character in "/\\*?#@" for character in value):
        raise ValueError("Invalid router address")
    url = urlsplit("//" + value)
    if not url.hostname:
        raise ValueError("Missing router host")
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
    port = url.port
    if port == 0:
        raise ValueError("Invalid port")
    return host, port


def normalize_address(address):
    host, port = split_address(address)
    return f"{host}:{port}" if port is not None else host


def normalize_addresses(text):
    addresses = tuple(dict.fromkeys(normalize_address(line) for line in text.splitlines() if line.strip()))
    if not addresses:
        raise ValueError("No router addresses")
    return addresses


def configured_addresses(settings):
    saved = settings["addresses"] or (settings["address"], *DEFAULT_ADDRESSES)
    addresses = {}
    for entry in saved:
        try:
            address = urlsplit(entry).netloc if "://" in entry else entry
            addresses[normalize_address(address)] = None
        except (ValueError, UnicodeError):
            continue
    return tuple(addresses) or DEFAULT_ADDRESSES


def is_router_document(url, addresses, protocol_mode="both"):
    if not isinstance(url, str):
        return False
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in DEFAULT_PORTS or protocol_mode not in ("both", parsed.scheme):
            return False
        host, port = split_address(parsed.netloc)
        port = port or DEFAULT_PORTS[parsed.scheme]
        if host in addresses or f"{host}:{port}" in addresses:
            return True
        return host == "www.asusrouter.com" and (
            "asusrouter.com" in addresses or f"asusrouter.com:{port}" in addresses
        )
    except (ValueError, UnicodeError):
        return False


def panel_url(address, protocol_mode):
    _host, port = split_address(address)
    scheme = ("https" if port in (443, 8443) else "http") if protocol_mode == "both" else protocol_mode
    return f"{scheme}://{address}/"
