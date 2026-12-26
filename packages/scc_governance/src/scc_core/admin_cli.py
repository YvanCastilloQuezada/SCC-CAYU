"""One-time local bootstrap for the initial SCC execution motor.

This command is intentionally offline: it is not an HTTP admin endpoint and
cannot authorize dispatch. The one-time token is read from a hidden prompt.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import hmac
import json
import os
from pathlib import Path

from .errors import AuthorizationError, ValidationError
from .motor_registry import MotorRegistry


def _verify_bootstrap_token() -> None:
    expected = os.environ.get("SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256", "").strip().lower()
    if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected):
        raise ValidationError("SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256 must be a 64-character SHA-256 hex digest")
    supplied = getpass.getpass("One-time SCC bootstrap token: ")
    actual = hashlib.sha256(supplied.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(actual, expected):
        raise AuthorizationError("SCC bootstrap token rejected")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scc-admin")
    commands = parser.add_subparsers(dest="command", required=True)
    bootstrap = commands.add_parser(
        "bootstrap-motor", help="create the initial motor and workload binding exactly once"
    )
    bootstrap.add_argument("--motor-id", required=True)
    bootstrap.add_argument("--motor-type", required=True)
    bootstrap.add_argument("--issuer", required=True)
    bootstrap.add_argument("--principal-id", required=True)
    bootstrap.add_argument(
        "--operator-id", required=True,
        help="operator identity asserted for the immutable bootstrap audit record",
    )
    args = parser.parse_args(argv)

    if args.command == "bootstrap-motor":
        _verify_bootstrap_token()
        database = os.environ.get("SCC_DATABASE_PATH", "").strip()
        if not database or database == ":memory:" or not Path(database).expanduser().is_absolute():
            raise ValidationError("SCC_DATABASE_PATH must be an absolute persistent database path")
        motor, binding = MotorRegistry(database).bootstrap_motor_binding(
            args.motor_id, args.motor_type, args.issuer, args.principal_id,
            created_by=args.operator_id,
        )
        print(json.dumps({
            "status": "BOOTSTRAPPED",
            "motor_id": motor.motor_id,
            "motor_status": motor.status,
            "binding_id": binding.binding_id,
            "issuer": binding.issuer,
            "principal_id": binding.principal_id,
            "operator_id": args.operator_id,
        }, sort_keys=True))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
