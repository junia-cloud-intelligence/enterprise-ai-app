"""Initialize schema once, as the authorized Azure SQL administrator."""
import re
from pathlib import Path
from backend.config.settings import azure_mode
from backend.services.db import connect

def main():
    if not azure_mode():
        raise SystemExit("Set APP_MODE=azure and verify the SQL target first.")
    sql = (Path(__file__).resolve().parents[1] / "database" / "azure.sql").read_text(encoding="utf-8")
    with connect(write=True) as conn:
        for batch in re.split(r"(?im)^\s*GO\s*$", sql):
            if batch.strip():
                conn.cursor().execute(batch)
    print("Schema initialization complete")

if __name__ == "__main__":
    main()
