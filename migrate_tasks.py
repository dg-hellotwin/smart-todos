#!/usr/bin/env python3
"""Migration script to convert old tasks.json format to new format with max_id."""

import json
import shutil
from datetime import datetime
from pathlib import Path
import sys


def migrate_tasks_file(tasks_file: Path) -> bool:
    """Migrate tasks.json from old format to new format.

    Old format: [{"id": 1, ...}, {"id": 2, ...}]
    New format: {"max_id": 2, "tasks": [{"id": 1, ...}, {"id": 2, ...}]}

    Args:
        tasks_file: Path to tasks.json file

    Returns:
        True if migration was performed, False if already in new format or no file
    """
    if not tasks_file.exists():
        print(f"No file found at {tasks_file}")
        return False

    # Load existing data
    try:
        with tasks_file.open() as f:
            data = json.load(f)
    except json.JSONDecodeError:
        print(f"Error: {tasks_file} contains invalid JSON")
        return False

    # Check if already in new format
    if isinstance(data, dict) and "max_id" in data and "tasks" in data:
        print(f"File {tasks_file} is already in new format")
        return False

    # Old format detected - create backup
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = tasks_file.with_suffix(f".json.backup.{timestamp}")
    shutil.copy(tasks_file, backup_file)
    print(f"Created backup: {backup_file}")

    # Migrate to new format
    if isinstance(data, list):
        tasks = data
        max_id = max([t["id"] for t in tasks], default=0)

        new_data = {
            "max_id": max_id,
            "tasks": tasks
        }

        # Save new format
        with tasks_file.open("w") as f:
            json.dump(new_data, f, indent=2, ensure_ascii=False)

        print(f"Successfully migrated {len(tasks)} tasks")
        print(f"Max ID set to: {max_id}")
        return True
    else:
        print(f"Error: Unexpected data format in {tasks_file}")
        return False


def main():
    """Main entry point for migration script."""
    if len(sys.argv) > 1:
        tasks_file = Path(sys.argv[1])
    else:
        tasks_file = Path(__file__).parent / "tasks.json"

    print(f"Migrating tasks file: {tasks_file}")
    success = migrate_tasks_file(tasks_file)

    if success:
        print("\nMigration complete!")
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
