"""Admin command line.

python -m app.cli create-user --email you@example.com --name "Dr You" --role admin
python -m app.cli list-users
python -m app.cli reset-password --email you@example.com
"""

import argparse
import getpass
import sys

from pydantic import ValidationError

from app.db.session import SessionLocal
from app.schemas.auth import UserCreate
from app.services import users


def _ask_password() -> str | None:
    password = getpass.getpass("Password (min 10 chars): ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.", file=sys.stderr)
        return None
    return password


def _create_user(args: argparse.Namespace) -> int:
    password = _ask_password()
    if password is None:
        return 1
    try:
        payload = UserCreate(
            email=args.email, full_name=args.name, password=password, role=args.role
        )
    except ValidationError as error:
        print(error, file=sys.stderr)
        return 1
    with SessionLocal() as db:
        try:
            user = users.create_user(db, **payload.model_dump())
        except users.DuplicateUserError as error:
            print(error, file=sys.stderr)
            return 1
    print(f"Created {user.role} {user.email} (id {user.id}).")
    return 0


def _list_users(_: argparse.Namespace) -> int:
    with SessionLocal() as db:
        rows = users.list_users(db)
    if not rows:
        print("No users yet. The API creates the first admin from .env on startup.")
    for user in rows:
        state = "active" if user.is_active else "inactive"
        print(f"{user.id:>3}  {user.email:<35} {user.role:<10} {state}")
    return 0


def _reset_password(args: argparse.Namespace) -> int:
    password = _ask_password()
    if password is None:
        return 1
    if len(password) < 10:
        print("Password must be at least 10 characters.", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        user = users.set_password(db, args.email, password)
        if user is not None:
            users.mark_verified(db, user)
    if user is None:
        print(
            f"No user with email {args.email}. Try: python -m app.cli list-users", file=sys.stderr
        )
        return 1
    print(f"Password updated for {user.email}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create-user", help="Create a clinician or admin account")
    create.add_argument("--email", required=True)
    create.add_argument("--name", required=True)
    create.add_argument("--role", choices=["clinician", "admin"], default="clinician")
    create.set_defaults(func=_create_user)

    sub.add_parser("list-users", help="Show all accounts").set_defaults(func=_list_users)

    reset = sub.add_parser("reset-password", help="Set a new password for an account")
    reset.add_argument("--email", required=True)
    reset.set_defaults(func=_reset_password)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
