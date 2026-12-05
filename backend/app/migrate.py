"""Idempotent local schema setup; never drops application data."""
from pathlib import Path
from app.database import get_connection
from app.checkpoints import setup_checkpoints


def main():
    with get_connection() as conn:
        conn.execute('SET statement_timeout = 0')
        conn.execute('SELECT pg_advisory_xact_lock(697401)')
        for path in sorted(Path('/schema').glob('[0-9]*.sql')):
            conn.execute(path.read_text(encoding='utf-8'), prepare=False)
    setup_checkpoints()
    print('Database schemas and checkpoints ready.')


if __name__ == '__main__':
    main()
