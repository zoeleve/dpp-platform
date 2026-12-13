"""
Creates the RSA key pair used to sign access tokens.

Usage: python scripts/generate_jwt_keys.py [output_dir]   (default: keys)
Existing keys are never overwritten.
"""
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def main(output_dir: str = "keys") -> None:
    out = Path(output_dir)
    private_path, public_path = out / "jwt_private.pem", out / "jwt_public.pem"
    if private_path.exists() or public_path.exists():
        sys.exit(f"Keys already exist in {out}, not overwriting.")

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    out.mkdir(parents=True, exist_ok=True)
    private_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ))
    public_path.write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    print(f"Created {private_path} and {public_path}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
