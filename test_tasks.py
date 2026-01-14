"""Unit tests for task manager."""

import json
import pytest
from pathlib import Path

import tasks


@pytest.fixture
def temp_tasks_file(tmp_path, monkeypatch):
    """Use temporary file for tasks."""
    tasks_file = tmp_path / "tasks.json"
    monkeypatch.setattr(tasks, "TASKS_FILE", tasks_file)
    return tasks_file


class TestLoadSaveTasks:
    def test_load_empty_when_no_file(self, temp_tasks_file):
        assert tasks.load_tasks() == []

    def test_save_and_load(self, temp_tasks_file):
        test_tasks = [{"id": 1, "description": "Test", "done": False}]
        tasks.save_tasks(test_tasks)
        assert tasks.load_tasks() == test_tasks


class TestAddTask:
    def test_add_task(self, temp_tasks_file, capsys):
        tasks.add_task("Buy milk")

        loaded = tasks.load_tasks()
        assert len(loaded) == 1
        assert loaded[0]["description"] == "Buy milk"
        assert loaded[0]["done"] is False
        assert loaded[0]["id"] == 1

        output = capsys.readouterr().out
        assert "Added task #1" in output

    def test_add_multiple_tasks(self, temp_tasks_file):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.add_task("Task 3")

        loaded = tasks.load_tasks()
        assert len(loaded) == 3
        assert loaded[0]["id"] == 1
        assert loaded[1]["id"] == 2
        assert loaded[2]["id"] == 3


class TestMarkDone:
    def test_mark_done(self, temp_tasks_file, capsys):
        tasks.add_task("Test task")
        tasks.mark_done(1)

        loaded = tasks.load_tasks()
        assert loaded[0]["done"] is True

        output = capsys.readouterr().out
        assert "Marked task #1 as done" in output

    def test_mark_done_not_found(self, temp_tasks_file, capsys):
        tasks.mark_done(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestMarkUndone:
    def test_mark_undone(self, temp_tasks_file, capsys):
        tasks.add_task("Test task")
        tasks.mark_done(1)
        tasks.mark_undone(1)

        loaded = tasks.load_tasks()
        assert loaded[0]["done"] is False

    def test_mark_undone_not_found(self, temp_tasks_file, capsys):
        tasks.mark_undone(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestRemoveTask:
    def test_remove_task(self, temp_tasks_file, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.remove_task(1)

        loaded = tasks.load_tasks()
        assert len(loaded) == 1
        assert loaded[0]["description"] == "Task 2"

    def test_remove_not_found(self, temp_tasks_file, capsys):
        tasks.remove_task(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestClearDone:
    def test_clear_done(self, temp_tasks_file, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.add_task("Task 3")
        tasks.mark_done(1)
        tasks.mark_done(3)

        tasks.clear_done()

        loaded = tasks.load_tasks()
        assert len(loaded) == 1
        assert loaded[0]["description"] == "Task 2"


class TestListTasks:
    def test_list_empty(self, temp_tasks_file, capsys):
        tasks.list_tasks()

        output = capsys.readouterr().out
        assert "No tasks yet" in output

    def test_list_hides_done_by_default(self, temp_tasks_file, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.mark_done(1)
        capsys.readouterr()  # clear output

        tasks.list_tasks(show_all=False)

        output = capsys.readouterr().out
        assert "Task 1" not in output
        assert "Task 2" in output

    def test_list_show_all(self, temp_tasks_file, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.mark_done(1)
        capsys.readouterr()  # clear output

        tasks.list_tasks(show_all=True)

        output = capsys.readouterr().out
        assert "Task 1" in output
        assert "Task 2" in output
        assert "[x]" in output
