from __future__ import annotations

import argparse
import sys
from contextlib import ExitStack
from typing import TextIO

from sqlalchemy.engine import create_engine
from sqlalchemy.schema import MetaData

try:
    import citext
except ImportError:
    citext = None

try:
    import geoalchemy2
except ImportError:
    geoalchemy2 = None

try:
    import pgvector.sqlalchemy
except ImportError:
    pgvector = None

if sys.version_info < (3, 10):
    from importlib_metadata import entry_points, version
else:
    from importlib.metadata import entry_points, version


def main() -> None:
    """Main entry point for the database schema inspection tool"""
    parser = argparse.ArgumentParser(
        description="Inspect database schema and extensions"
    )
    parser.add_argument(
        "url",
        help="Database URL (e.g., postgresql://user:pass@host/dbname)"
    )
    parser.add_argument(
        "--extensions",
        action="store_true",
        help="List available PostgreSQL extensions"
    )
    parser.add_argument(
        "--tables",
        action="store_true",
        help="List all tables in the database"
    )
    
    args = parser.parse_args()
    
    engine = create_engine(args.url)
    metadata = MetaData()
    metadata.reflect(bind=engine)
    
    if args.extensions:
        with engine.connect() as conn:
            result = conn.execute("SELECT * FROM pg_available_extensions")
            for row in result:
                print(row[0])
    
    if args.tables:
        for table in metadata.tables.values():
            print(table.name)
    
    if not args.extensions and not args.tables:
        print("No action specified. Use --extensions or --tables")
