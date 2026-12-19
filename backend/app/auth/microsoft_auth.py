"""
Microsoft Entra ID (Azure AD) JWT token validation middleware.
Validates Bearer tokens issued by Microsoft to protect all API routes.
"""
import os
import json
import time
import base64
import struct
import httpx
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

TENANT_ID = os.getenv("AZURE_TENANT_ID", "a08bec94-3764-4f0b-ae13-ca92b5c0146f")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID", "039c8b86-9d48-40a5-8123-bf3a2054cab5")

JWKS_URI = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"
VALID_ISSUERS = [
    f"https://login.microsoftonline.com/{TENANT_ID}/v2.0",
    f"https://sts.windows.net/{TENANT_ID}/",
]

# Cache JWKS keys to avoid repeated network calls
_jwks_cache: dict = {}
_jwks_fetched_at: float = 0
_JWKS_TTL = 3600  # refresh every 1 hour

security = HTTPBearer(auto_error=False)


async def _get_jwks() -> dict:
    """Fetch and cache Microsoft's public signing keys (JWKS)."""
    global _jwks_cache, _jwks_fetched_at
    now = time.time()
    if _jwks_cache and (now - _jwks_fetched_at) < _JWKS_TTL:
        return _jwks_cache
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(JWKS_URI)
        resp.raise_for_status()
        _jwks_cache = {k["kid"]: k for k in resp.json().get("keys", [])}
        _jwks_fetched_at = now
    return _jwks_cache


def _b64decode_padding(s: str) -> bytes:
    """Base64url decode with padding fix."""
    s += "=" * (4 - len(s) % 4)
    return base64.urlsafe_b64decode(s)


def _decode_jwt_header(token: str) -> dict:
    """Decode JWT header without verification."""
    header_b64 = token.split(".")[0]
    return json.loads(_b64decode_padding(header_b64))


def _decode_jwt_payload(token: str) -> dict:
    """Decode JWT payload without verification."""
    payload_b64 = token.split(".")[1]
    return json.loads(_b64decode_padding(payload_b64))


def _verify_jwt_signature(token: str, jwk: dict) -> bool:
    """Verify RS256 JWT signature using the JWK public key."""
    try:
        from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding

        # Build RSA public key from JWK n and e
        n = int.from_bytes(_b64decode_padding(jwk["n"]), "big")
        e = int.from_bytes(_b64decode_padding(jwk["e"]), "big")
        pub_key = RSAPublicNumbers(e, n).public_key(default_backend())

        header_payload = ".".join(token.split(".")[:2]).encode()
        signature = _b64decode_padding(token.split(".")[2])

        pub_key.verify(signature, header_payload, padding.PKCS1v15(), hashes.SHA256())
        return True
    except Exception:
        return False


async def validate_token(token: str) -> dict:
    """
    Validate a Microsoft Entra ID JWT access token.
    Returns the decoded payload on success, raises HTTPException on failure.
    """
    try:
        header = _decode_jwt_header(token)
        payload = _decode_jwt_payload(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")

    # Check expiry
    now = int(time.time())
    if payload.get("exp", 0) < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")

    # Check not-before
    if payload.get("nbf", now) > now + 60:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token not yet valid")

    # Check issuer
    iss = payload.get("iss", "")
    if not any(iss.startswith(v) for v in VALID_ISSUERS):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid issuer: {iss}")

    # Check audience — must match our Client ID
    aud = payload.get("aud", "")
    valid_audiences = [CLIENT_ID, f"api://{CLIENT_ID}"]
    if aud not in valid_audiences and not any(str(aud).startswith(a) for a in valid_audiences):
        # Some tokens use 00000003-0000-0000-c000-000000000000 (Graph)
        # Allow Graph tokens for profile reads
        if aud != "00000003-0000-0000-c000-000000000000":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid audience: {aud}")

    # Verify signature using Microsoft's public keys
    kid = header.get("kid", "")
    jwks = await _get_jwks()
    jwk = jwks.get(kid)
    if not jwk:
        # Refresh JWKS cache and retry once
        global _jwks_fetched_at
        _jwks_fetched_at = 0
        jwks = await _get_jwks()
        jwk = jwks.get(kid)

    if jwk and not _verify_jwt_signature(token, jwk):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token signature invalid")

    return payload


class MicrosoftUser:
    """Represents an authenticated Microsoft Entra ID user."""
    def __init__(self, payload: dict):
        self.user_id: str = payload.get("oid") or payload.get("sub", "unknown")
        self.email: str = (
            payload.get("upn") or
            payload.get("preferred_username") or
            payload.get("email") or
            "unknown@enterprise.com"
        )
        self.name: str = payload.get("name") or self.email.split("@")[0]
        self.tenant_id: str = payload.get("tid", "")
        self.roles: list = payload.get("roles", [])
        self.scopes: str = payload.get("scp", "")
        self.payload: dict = payload

    @property
    def is_admin(self) -> bool:
        configured_admins = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "admin@techashu.tech").split(",") if e.strip()]
        return "Admin" in self.roles or "admin" in self.roles or self.email.lower() in configured_admins

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "name": self.name,
            "tenant_id": self.tenant_id,
            "roles": self.roles,
            "is_admin": self.is_admin,
        }


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> MicrosoftUser:
    """
    FastAPI dependency that validates the Bearer token and returns the authenticated user.
    Use as: current_user: MicrosoftUser = Depends(get_current_user)
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No authentication credentials provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = await validate_token(credentials.credentials)
    return MicrosoftUser(payload)


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[MicrosoftUser]:
    """
    Optional auth dependency — returns None if no token provided instead of raising 401.
    Use for endpoints that work both authenticated and unauthenticated.
    """
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = await validate_token(credentials.credentials)
        return MicrosoftUser(payload)
    except HTTPException:
        return None


async def admin_required(
    current_user: Optional[MicrosoftUser] = Depends(get_optional_user)
) -> MicrosoftUser:
    """
    FastAPI dependency that validates admin access.
    Requires that the authenticated Microsoft user has the Admin role
    or matches an authorized admin email (e.g., admin@techashu.tech).
    """
    # Allow dev mode bypass if no auth is configured
    if os.getenv("REQUIRE_AUTH", "false").lower() != "true" and not current_user:
        # Development fallback: synthetic admin user
        return MicrosoftUser({
            "oid": "dev-admin-id",
            "preferred_username": "admin@techashu.tech",
            "roles": ["Admin"],
            "name": "TechAshu Admin (Dev Mode)"
        })

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required. Please sign in with an Admin account.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: {current_user.email} is not authorized for the Admin Console."
        )
    return current_user
