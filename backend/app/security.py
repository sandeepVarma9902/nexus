import base64, hashlib, hmac, ipaddress, json, os, secrets, socket, time
from urllib.parse import urlparse
from .config import JWT_SECRET, JWT_TTL_HOURS

# --- Passwords: PBKDF2-HMAC-SHA256 ---
def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 240_000)
    return f"pbkdf2$240000${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"

def verify_password(pw: str, stored: str) -> bool:
    try:
        _, iters, salt_b64, dk_b64 = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), base64.b64decode(salt_b64), int(iters))
        return hmac.compare_digest(dk, base64.b64decode(dk_b64))
    except Exception:
        return False

# --- JWT: HS256 via stdlib (no extra dependency) ---
def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def create_jwt(user_id: str) -> str:
    header = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64u(json.dumps({"sub": user_id, "exp": int(time.time()) + JWT_TTL_HOURS * 3600}).encode())
    sig = _b64u(hmac.new(JWT_SECRET.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"

def decode_jwt(token: str):
    try:
        header, payload, sig = token.split(".")
        expected = _b64u(hmac.new(JWT_SECRET.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected): return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if data.get("exp", 0) < time.time(): return None
        return data.get("sub")
    except Exception:
        return None

# --- API keys: shown once, stored as SHA-256 hash ---
def new_api_key():
    raw = "nx_" + secrets.token_urlsafe(32)
    return raw, hashlib.sha256(raw.encode()).hexdigest()

def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()

# --- SSRF guard for external agent endpoints ---
def validate_external_url(url: str) -> str:
    """Raise ValueError if url is not a public http(s) endpoint."""
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        raise ValueError("endpoint_url must use http or https")
    host = p.hostname
    if not host:
        raise ValueError("endpoint_url must include a host")
    if host.lower() in ("localhost",) or host.lower().endswith(".local"):
        raise ValueError("endpoint_url host is blocked (local/private)")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise ValueError("endpoint_url host cannot be resolved")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise ValueError("endpoint_url resolves to a blocked private/local address")
    return url
