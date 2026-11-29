import argparse
import getpass
import json
import os

from src.auth import TEACHERS_FILE, hash_password, load_teachers


def add_teacher(username: str) -> None:
    normalized_username = username.strip()
    if not normalized_username:
        raise ValueError("Username cannot be empty")

    teachers = load_teachers()
    if normalized_username in teachers:
        raise ValueError(f"Teacher '{normalized_username}' already exists")

    password = getpass.getpass("Assign password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Passwords do not match")
    if len(password) < 12:
        raise ValueError("Teacher passwords must be at least 12 characters")

    teachers[normalized_username] = hash_password(password)
    TEACHERS_FILE.write_text(
        json.dumps({"teachers": teachers}, indent=2) + "\n",
        encoding="utf-8",
    )
    os.chmod(TEACHERS_FILE, 0o600)
    print(f"Added teacher '{normalized_username}' to {TEACHERS_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Manage teacher credentials for the activities app"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_parser = subparsers.add_parser("add", help="Add a teacher account")
    add_parser.add_argument("username")
    args = parser.parse_args()

    if args.command == "add":
        add_teacher(args.username)


if __name__ == "__main__":
    main()
