"""Unit tests for the storage layer."""

import json
import pytest
from datetime import datetime
from pathlib import Path
from storage import TaskStorage


class TestStorageInitialization:
    """Tests for storage initialization."""

    def test_empty_storage_initialization(self, tmp_path):
        """Test initializing storage with no existing file."""
        storage_file = tmp_path / "tasks.json"
        storage = TaskStorage(storage_file)

        assert storage.max_id == 0
        assert storage.tasks == []
        assert storage.tasks_file == storage_file

    def test_load_old_format(self, tmp_path):
        """Test auto-migration from old format [tasks] to new format."""
        storage_file = tmp_path / "tasks.json"

        # Create old format file
        old_format = [
            {"id": 1, "description": "Task 1", "done": False, "created": "2025-01-01T12:00:00"},
            {"id": 2, "description": "Task 2", "done": True, "created": "2025-01-01T13:00:00"},
        ]
        with storage_file.open("w") as f:
            json.dump(old_format, f)

        # Load storage - should auto-migrate
        storage = TaskStorage(storage_file)

        assert storage.max_id == 2
        assert len(storage.tasks) == 2
        assert storage.tasks[0]["id"] == 1
        assert storage.tasks[1]["id"] == 2

        # Verify new format was saved
        with storage_file.open() as f:
            data = json.load(f)
        assert "max_id" in data
        assert "tasks" in data
        assert data["max_id"] == 2

    def test_load_new_format(self, tmp_path):
        """Test loading storage in new format."""
        storage_file = tmp_path / "tasks.json"

        # Create new format file
        new_format = {
            "max_id": 5,
            "tasks": [
                {"id": 1, "description": "Task 1", "done": False, "created": "2025-01-01T12:00:00"},
                {"id": 5, "description": "Task 5", "done": False, "created": "2025-01-01T13:00:00"},
            ]
        }
        with storage_file.open("w") as f:
            json.dump(new_format, f)

        storage = TaskStorage(storage_file)

        assert storage.max_id == 5
        assert len(storage.tasks) == 2

    def test_corrupted_file(self, tmp_path):
        """Test handling of corrupted JSON file."""
        storage_file = tmp_path / "tasks.json"

        # Create corrupted file
        with storage_file.open("w") as f:
            f.write("{ invalid json }")

        storage = TaskStorage(storage_file)

        # Should start fresh
        assert storage.max_id == 0
        assert storage.tasks == []


class TestAddTask:
    """Tests for adding tasks."""

    def test_add_first_task(self, tmp_path):
        """Test adding the first task gets ID 1."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime(2025, 1, 1, 12, 0, 0)

        task = storage.add_task("First task", created)

        assert task["id"] == 1
        assert task["description"] == "First task"
        assert task["done"] is False
        assert task["created"] == "2025-01-01T12:00:00"
        assert storage.max_id == 1

    def test_sequential_id_generation(self, tmp_path):
        """Test that IDs are generated sequentially."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task1 = storage.add_task("Task 1", created)
        task2 = storage.add_task("Task 2", created)
        task3 = storage.add_task("Task 3", created)

        assert task1["id"] == 1
        assert task2["id"] == 2
        assert task3["id"] == 3
        assert storage.max_id == 3

    def test_id_persistence_after_remove(self, tmp_path):
        """Test that max_id doesn't decrement after removing tasks."""
        storage_file = tmp_path / "tasks.json"
        storage = TaskStorage(storage_file)
        created = datetime.now()

        # Add 3 tasks
        storage.add_task("Task 1", created)
        storage.add_task("Task 2", created)
        storage.add_task("Task 3", created)

        # Remove task 2
        storage.remove_task(2)

        # Add another task - should get ID 4, not 3
        task4 = storage.add_task("Task 4", created)
        assert task4["id"] == 4
        assert storage.max_id == 4

        # Reload storage and verify max_id persisted
        storage2 = TaskStorage(storage_file)
        assert storage2.max_id == 4

        task5 = storage2.add_task("Task 5", created)
        assert task5["id"] == 5


class TestListTasks:
    """Tests for listing tasks."""

    def test_list_empty(self, tmp_path):
        """Test listing when no tasks exist."""
        storage = TaskStorage(tmp_path / "tasks.json")
        tasks = storage.list_tasks()
        assert tasks == []

    def test_list_tasks(self, tmp_path):
        """Test listing all tasks."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        storage.add_task("Task 1", created)
        storage.add_task("Task 2", created)

        tasks = storage.list_tasks()
        assert len(tasks) == 2
        assert tasks[0]["description"] == "Task 1"
        assert tasks[1]["description"] == "Task 2"

    def test_list_returns_copy(self, tmp_path):
        """Test that list_tasks returns a copy, not the original list."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        storage.add_task("Task 1", created)
        tasks = storage.list_tasks()

        # Modify returned list
        tasks.append({"id": 999, "description": "Fake", "done": False, "created": created.isoformat()})

        # Original should be unchanged
        assert len(storage.list_tasks()) == 1


class TestMarkDone:
    """Tests for marking tasks as done."""

    def test_mark_existing_task_done(self, tmp_path):
        """Test marking an existing task as done."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task = storage.add_task("Task 1", created)
        assert task["done"] is False

        updated = storage.mark_done(task["id"])
        assert updated is not None
        assert updated["done"] is True
        assert updated["id"] == task["id"]

    def test_mark_nonexistent_task_done(self, tmp_path):
        """Test marking a nonexistent task returns None."""
        storage = TaskStorage(tmp_path / "tasks.json")
        result = storage.mark_done(999)
        assert result is None

    def test_mark_done_persists(self, tmp_path):
        """Test that marking done persists to file."""
        storage_file = tmp_path / "tasks.json"
        storage = TaskStorage(storage_file)
        created = datetime.now()

        task = storage.add_task("Task 1", created)
        storage.mark_done(task["id"])

        # Reload and verify
        storage2 = TaskStorage(storage_file)
        task = storage2.get_task_by_id(1)
        assert task["done"] is True


class TestMarkUndone:
    """Tests for marking tasks as not done."""

    def test_mark_done_task_undone(self, tmp_path):
        """Test marking a done task as undone."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task = storage.add_task("Task 1", created)
        storage.mark_done(task["id"])

        updated = storage.mark_undone(task["id"])
        assert updated is not None
        assert updated["done"] is False

    def test_mark_nonexistent_task_undone(self, tmp_path):
        """Test marking a nonexistent task returns None."""
        storage = TaskStorage(tmp_path / "tasks.json")
        result = storage.mark_undone(999)
        assert result is None


class TestRemoveTask:
    """Tests for removing tasks."""

    def test_remove_existing_task(self, tmp_path):
        """Test removing an existing task."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task = storage.add_task("Task 1", created)
        result = storage.remove_task(task["id"])

        assert result is True
        assert len(storage.list_tasks()) == 0

    def test_remove_nonexistent_task(self, tmp_path):
        """Test removing a nonexistent task returns False."""
        storage = TaskStorage(tmp_path / "tasks.json")
        result = storage.remove_task(999)
        assert result is False

    def test_remove_task_persists(self, tmp_path):
        """Test that removal persists to file."""
        storage_file = tmp_path / "tasks.json"
        storage = TaskStorage(storage_file)
        created = datetime.now()

        task1 = storage.add_task("Task 1", created)
        task2 = storage.add_task("Task 2", created)
        storage.remove_task(task1["id"])

        # Reload and verify
        storage2 = TaskStorage(storage_file)
        tasks = storage2.list_tasks()
        assert len(tasks) == 1
        assert tasks[0]["id"] == task2["id"]


class TestClearDone:
    """Tests for clearing done tasks."""

    def test_clear_done_tasks(self, tmp_path):
        """Test removing all done tasks."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task1 = storage.add_task("Task 1", created)
        task2 = storage.add_task("Task 2", created)
        task3 = storage.add_task("Task 3", created)

        storage.mark_done(task1["id"])
        storage.mark_done(task3["id"])

        removed = storage.clear_done()

        assert removed == 2
        tasks = storage.list_tasks()
        assert len(tasks) == 1
        assert tasks[0]["id"] == task2["id"]

    def test_clear_done_when_none_done(self, tmp_path):
        """Test clearing when no tasks are done."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        storage.add_task("Task 1", created)
        removed = storage.clear_done()

        assert removed == 0
        assert len(storage.list_tasks()) == 1

    def test_clear_done_when_empty(self, tmp_path):
        """Test clearing when no tasks exist."""
        storage = TaskStorage(tmp_path / "tasks.json")
        removed = storage.clear_done()
        assert removed == 0


class TestGetStats:
    """Tests for getting task statistics."""

    def test_stats_empty(self, tmp_path):
        """Test stats when no tasks exist."""
        storage = TaskStorage(tmp_path / "tasks.json")
        total, done = storage.get_stats()
        assert total == 0
        assert done == 0

    def test_stats_with_tasks(self, tmp_path):
        """Test stats with mixed done/undone tasks."""
        storage = TaskStorage(tmp_path / "tasks.json")
        created = datetime.now()

        task1 = storage.add_task("Task 1", created)
        task2 = storage.add_task("Task 2", created)
        task3 = storage.add_task("Task 3", created)

        storage.mark_done(task1["id"])
        storage.mark_done(task2["id"])

        total, done = storage.get_stats()
        assert total == 3
        assert done == 2


class TestMaxIdPersistence:
    """Tests for max_id persistence across reloads."""

    def test_max_id_persists_after_reload(self, tmp_path):
        """Test that max_id persists correctly after reload."""
        storage_file = tmp_path / "tasks.json"
        created = datetime.now()

        # Create storage and add tasks
        storage1 = TaskStorage(storage_file)
        storage1.add_task("Task 1", created)
        storage1.add_task("Task 2", created)
        storage1.add_task("Task 3", created)

        # Remove task 2
        storage1.remove_task(2)

        # Reload storage
        storage2 = TaskStorage(storage_file)
        assert storage2.max_id == 3

        # Add new task - should be ID 4
        task = storage2.add_task("Task 4", created)
        assert task["id"] == 4

    def test_max_id_after_clear_done(self, tmp_path):
        """Test that max_id doesn't change after clearing done tasks."""
        storage_file = tmp_path / "tasks.json"
        storage = TaskStorage(storage_file)
        created = datetime.now()

        # Add 3 tasks, mark all done, clear
        storage.add_task("Task 1", created)
        storage.add_task("Task 2", created)
        storage.add_task("Task 3", created)

        storage.mark_done(1)
        storage.mark_done(2)
        storage.mark_done(3)

        storage.clear_done()

        # max_id should still be 3
        assert storage.max_id == 3

        # Next task should be ID 4
        task = storage.add_task("Task 4", created)
        assert task["id"] == 4
