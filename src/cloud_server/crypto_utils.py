"""ECDSA P-256 and SHA-256 signing/verification utilities for EV OTA manifests."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


KEYS_DIR = Path(__file__).parent / "keys"
PRIVATE_KEY_PATH = KEYS_DIR / "ota_signing_private.pem"
PUBLIC_KEY_PATH = KEYS_DIR / "ota_signing_public.pem"


def ensure_keypair() -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Load or generate an ECDSA P-256 signing keypair for the Cloud OTA server."""
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    if PRIVATE_KEY_PATH.exists() and PUBLIC_KEY_PATH.exists():
        private_key = serialization.load_pem_private_key(
            PRIVATE_KEY_PATH.read_bytes(), password=None
        )
        public_key = serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())
        assert isinstance(private_key, ec.EllipticCurvePrivateKey)
        assert isinstance(public_key, ec.EllipticCurvePublicKey)
        return private_key, public_key

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    PRIVATE_KEY_PATH.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    PUBLIC_KEY_PATH.write_bytes(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    return private_key, public_key


def get_public_key_pem() -> str:
    """Return the PEM-encoded ECDSA P-256 public key for embedding in RPi & ESP32."""
    _, public_key = ensure_keypair()
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")


def sha256_hex(data: bytes) -> str:
    """Compute lowercase hex SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()


def canonical_manifest_bytes(manifest: dict[str, Any]) -> bytes:
    """Serialize manifest fields (excluding signature) deterministically for signing."""
    payload = {k: v for k, v in manifest.items() if k != "signature"}
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_manifest(manifest: dict[str, Any]) -> str:
    """Sign canonical manifest JSON using ECDSA P-256 + SHA-256, returning base64 DER signature."""
    private_key, _ = ensure_keypair()
    sig_der = private_key.sign(
        canonical_manifest_bytes(manifest),
        ec.ECDSA(hashes.SHA256()),
    )
    return base64.b64encode(sig_der).decode("ascii")


def verify_manifest_signature(manifest: dict[str, Any]) -> bool:
    """Verify a manifest's ECDSA P-256 signature."""
    sig_b64 = manifest.get("signature")
    if not sig_b64:
        return False
    _, public_key = ensure_keypair()
    try:
        sig_der = base64.b64decode(sig_b64)
        public_key.verify(
            sig_der,
            canonical_manifest_bytes(manifest),
            ec.ECDSA(hashes.SHA256()),
        )
        return True
    except Exception:
        return False

