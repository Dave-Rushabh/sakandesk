"""Create the first admin of a new installation:  python -m app.create_admin"""

from getpass import getpass

from pydantic import ValidationError

from app.db import SessionLocal
from app.models import Role, Staff
from app.schemas import StaffCreate
from app.security import hasher


def main() -> None:
    email = input("Email: ")
    name = input("Name: ")
    password = getpass("Password (12 characters or more, not shown while you type): ")
    if password != getpass("Password again: "):
        raise SystemExit("The passwords are different.")
    try:
        person = StaffCreate(email=email, name=name, role=Role.ADMIN, temporary_password=password)
    except ValidationError as error:
        # Never print the error itself: it contains the password.
        raise SystemExit(f"Check: {', '.join(str(x['loc'][0]) for x in error.errors())}") from None
    with SessionLocal() as session:
        session.add(
            Staff(
                email=person.email,
                name=person.name,
                role=person.role,
                password_hash=hasher.hash(password),
                must_change_password=False,
            )
        )
        session.commit()
    print(f"{person.name} can now sign in as an admin.")


if __name__ == "__main__":
    main()
