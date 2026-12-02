"""
Create an administrator account, or promote an existing user to admin.

Run from the backend folder:

    .venv/bin/python create_admin.py admin@example.com

If the email already has an account it becomes an admin (and is re-enabled).
Otherwise you're asked for a name and password and a new admin is created.
"""
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import validate_password_strength


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python create_admin.py <email>")
        return 1

    email = sys.argv[1].strip().lower()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))

        if user is not None:
            if user.role == "admin" and user.is_active:
                print(f"{email} is already an administrator.")
                return 0

            user.role = "admin"
            user.is_active = True
            db.commit()
            print(f"{email} is now an administrator.")
            return 0

        full_name = input("Full name: ").strip()
        if len(full_name) < 3:
            print("Full name must be at least 3 characters.")
            return 1

        password = getpass.getpass("Password: ")
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords do not match.")
            return 1

        try:
            if len(password) < 8:
                raise ValueError("Password must be at least 8 characters")
            validate_password_strength(password)
        except (ValueError, ValidationError) as e:
            print(e)
            return 1

        db.add(
            User(
                full_name=full_name[:100],
                email=email,
                password_hash=hash_password(password),
                role="admin",
            )
        )
        db.commit()
        print(f"Administrator {email} created.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
