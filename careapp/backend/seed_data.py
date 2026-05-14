import argparse

from app.database import SessionLocal, ensure_schemas_exist
from app.seed import seed_database


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed CareApp default users and apps")
    parser.add_argument(
        "--reset-defaults",
        action="store_true",
        help="overwrite the bundled admin/demo accounts and default app values",
    )
    args = parser.parse_args()

    ensure_schemas_exist()
    db = SessionLocal()
    try:
        seed_database(db, overwrite_defaults=args.reset_defaults)
    finally:
        db.close()


if __name__ == "__main__":
    main()
