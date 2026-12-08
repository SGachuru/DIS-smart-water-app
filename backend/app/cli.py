import argparse
import sys

from app.database import SessionLocal, create_tables
from app.services.customer_auth import issue_customer_invite, normalize_email


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage DIS Smart Water customer portal access.")
    commands = parser.add_subparsers(dest="command", required=True)
    invite = commands.add_parser("invite-customer", help="Create a one-time customer activation code.")
    invite.add_argument("--email", required=True)
    invite.add_argument("--expires-in-days", type=int, default=7)
    args = parser.parse_args()

    if args.expires_in_days < 1 or args.expires_in_days > 30:
        parser.error("--expires-in-days must be between 1 and 30")

    create_tables()
    email = normalize_email(args.email)
    with SessionLocal() as db:
        try:
            token = issue_customer_invite(db, email, args.expires_in_days)
        except ValueError as error:
            print(str(error), file=sys.stderr)
            return 1

    print(f"Activation code for {email} (expires in {args.expires_in_days} days):")
    print(token)
    print("Share this code privately; it can only be used once.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
