"""Initialize ShopSphere PostgreSQL database schema."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402


def main() -> None:
    env_name = os.environ.get("FLASK_ENV", "development")
    app = create_app(env_name)
    with app.app_context():
        db.create_all()
        print(f"Initialized database schema successfully using {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1]}.")


if __name__ == "__main__":
    main()
