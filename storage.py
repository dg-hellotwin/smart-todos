"""File-based storage layer for tasks with proper ID management."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional


class TaskStorage:
    """Manages task persistence with auto-incrementing IDs."""

    def __init__(self, tasks_file: Path):
        """Initialize storage with the given file path.

        Args:
            tasks_file: Path to the tasks JSON file
        """
        self.tasks_file = tasks_file
        self.max_id = 0
        self.tasks = []
        self._load()

    def _load(self):
        """Load tasks from file, auto-migrating old format if needed."""
        if not self.tasks_file.exists():
            self.tasks = []
            self.max_id = 0
            return

        try:
            with self.tasks_file.open() as f:
                data = json.load(f)

            # Old format: [tasks]
            if isinstance(data, list):
                self.tasks = data
                self.max_id = max([t["id"] for t in self.tasks], default=0)
                self._save()  # Migrate to new format
            # New format: {"max_id": ..., "tasks": [...]}
            else:
                self.max_id = data.get("max_id", 0)
                self.tasks = data.get("tasks", [])
        except (json.JSONDecodeError, KeyError):
            # Corrupted file, start fresh
            self.tasks = []
            self.max_id = 0

    def _save(self):
        """Save tasks to file in new format."""
        self.tasks_file.parent.mkdir(parents=True, exist_ok=True)
        with self.tasks_file.open("w") as f:
            json.dump({
                "max_id": self.max_id,
                "tasks": self.tasks
            }, f, indent=2, ensure_ascii=False)

    def add_task(self, description: str, created: datetime) -> dict:
        """Add a new task.

        Args:
            description: Task description
            created: Creation timestamp

        Returns:
            The created task dict
        """
        self.max_id += 1
        task = {
            "id": self.max_id,
            "description": description,
            "done": False,
            "created": created.isoformat()
        }
        self.tasks.append(task)
        self._save()
        return task

    def list_tasks(self) -> list[dict]:
        """Get all tasks.

        Returns:
            List of all tasks
        """
        return self.tasks.copy()

    def get_task_by_id(self, task_id: int) -> Optional[dict]:
        """Find a task by ID.

        Args:
            task_id: The task ID to find

        Returns:
            The task dict if found, None otherwise
        """
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        return None

    def mark_done(self, task_id: int) -> Optional[dict]:
        """Mark a task as done.

        Args:
            task_id: The task ID to mark

        Returns:
            The updated task if found, None otherwise
        """
        task = self.get_task_by_id(task_id)
        if task:
            task["done"] = True
            self._save()
        return task

    def mark_undone(self, task_id: int) -> Optional[dict]:
        """Mark a task as not done.

        Args:
            task_id: The task ID to mark

        Returns:
            The updated task if found, None otherwise
        """
        task = self.get_task_by_id(task_id)
        if task:
            task["done"] = False
            self._save()
        return task

    def remove_task(self, task_id: int) -> bool:
        """Remove a task by ID.

        Args:
            task_id: The task ID to remove

        Returns:
            True if task was found and removed, False otherwise
        """
        for i, task in enumerate(self.tasks):
            if task["id"] == task_id:
                self.tasks.pop(i)
                self._save()
                return True
        return False

    def clear_done(self) -> int:
        """Remove all completed tasks.

        Returns:
            Number of tasks removed
        """
        original_count = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t["done"]]
        removed_count = original_count - len(self.tasks)
        if removed_count > 0:
            self._save()
        return removed_count

    def get_stats(self) -> tuple[int, int]:
        """Get task statistics.

        Returns:
            Tuple of (total_count, done_count)
        """
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t["done"])
        return total, done
