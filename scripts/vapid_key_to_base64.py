#!/usr/bin/env python
"""Convert VAPID private key PEM to web-push base64 format.

Generate the key file with:
openssl ecparam -name prime256v1 -genkey -noout -out vapid_private.pem
"""

import argparse
import base64
import pathlib

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePrivateKey


def main() -> None:
    """Convert VAPID private key PEM to web-push base64 format."""
    parser = argparse.ArgumentParser(
        description=__doc__,
    )
    parser.add_argument(
        "private_key_path",
        help="Path to the VAPID private key PEM file",
        type=pathlib.Path,
    )
    args = parser.parse_args()

    # Load the private key from PEM file
    with open(args.private_key_path, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None,
            backend=default_backend(),
        )

    if not isinstance(private_key, EllipticCurvePrivateKey):
        raise TypeError("VAPID key must be an Elliptic Curve key")

    # Get raw bytes and convert to URL-safe base64
    private_bytes = private_key.private_numbers().private_value.to_bytes(32, "big")
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )

    private_b64 = base64.urlsafe_b64encode(private_bytes).decode().rstrip("=")
    public_b64 = base64.urlsafe_b64encode(public_bytes).decode().rstrip("=")

    print(f"VAPID_PRIVATE_KEY={private_b64}")  # noqa: T201
    print(f"VAPID_PUBLIC_KEY={public_b64}")  # noqa: T201


if __name__ == "__main__":
    main()
