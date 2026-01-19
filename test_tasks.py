"""Unit tests for CLI task manager with gRPC backend."""

import pytest
import grpc
from concurrent import futures
from pathlib import Path

import tasks
from generated import tasks_pb2_grpc
from service import TaskServiceServicer
from storage import TaskStorage
import config


@pytest.fixture
def grpc_test_server(tmp_path, monkeypatch):
    """Start test gRPC server and configure CLI to use it."""
    # Create storage with temp file
    storage_file = tmp_path / "test_tasks.json"
    storage = TaskStorage(storage_file)

    # Create and start server
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    tasks_pb2_grpc.add_TaskServiceServicer_to_server(
        TaskServiceServicer(storage), server
    )
    port = server.add_insecure_port('[::]:0')  # Random free port
    server.start()

    # Redirect CLI to test server
    test_address = f'localhost:{port}'
    monkeypatch.setattr(config, "GRPC_ADDRESS", test_address)

    yield storage_file

    # Cleanup
    server.stop(grace=1)


class TestAddTask:
    def test_add_task(self, grpc_test_server, capsys):
        tasks.add_task("Buy milk")

        output = capsys.readouterr().out
        assert "Added task #1" in output

    def test_add_multiple_tasks(self, grpc_test_server, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.add_task("Task 3")

        # Verify via list
        tasks.list_tasks(show_all=True)
        output = capsys.readouterr().out
        assert "Task 1" in output
        assert "Task 2" in output
        assert "Task 3" in output


class TestMarkDone:
    def test_mark_done(self, grpc_test_server, capsys):
        tasks.add_task("Test task")
        capsys.readouterr()  # clear output

        tasks.mark_done(1)

        output = capsys.readouterr().out
        assert "Marked task #1 as done" in output

    def test_mark_done_not_found(self, grpc_test_server, capsys):
        tasks.mark_done(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestMarkUndone:
    def test_mark_undone(self, grpc_test_server, capsys):
        tasks.add_task("Test task")
        tasks.mark_done(1)
        capsys.readouterr()  # clear output

        tasks.mark_undone(1)

        output = capsys.readouterr().out
        assert "Marked task #1 as not done" in output

    def test_mark_undone_not_found(self, grpc_test_server, capsys):
        tasks.mark_undone(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestRemoveTask:
    def test_remove_task(self, grpc_test_server, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        capsys.readouterr()  # clear output

        tasks.remove_task(1)

        output = capsys.readouterr().out
        assert "Removed task #1" in output

        # Verify via list
        tasks.list_tasks(show_all=True)
        output = capsys.readouterr().out
        assert "Task 2" in output
        assert "Task 1" not in output

    def test_remove_not_found(self, grpc_test_server, capsys):
        tasks.remove_task(999)

        output = capsys.readouterr().out
        assert "not found" in output


class TestClearDone:
    def test_clear_done(self, grpc_test_server, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.add_task("Task 3")
        tasks.mark_done(1)
        tasks.mark_done(3)
        capsys.readouterr()  # clear output

        tasks.clear_done()

        output = capsys.readouterr().out
        assert "Cleared 2 completed task(s)" in output

        # Verify via list
        tasks.list_tasks(show_all=True)
        output = capsys.readouterr().out
        assert "Task 2" in output
        assert "Task 1" not in output
        assert "Task 3" not in output


class TestListTasks:
    def test_list_empty(self, grpc_test_server, capsys):
        tasks.list_tasks()

        output = capsys.readouterr().out
        assert "No tasks yet" in output

    def test_list_hides_done_by_default(self, grpc_test_server, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.mark_done(1)
        capsys.readouterr()  # clear output

        tasks.list_tasks(show_all=False)

        output = capsys.readouterr().out
        assert "Task 1" not in output
        assert "Task 2" in output

    def test_list_show_all(self, grpc_test_server, capsys):
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.mark_done(1)
        capsys.readouterr()  # clear output

        tasks.list_tasks(show_all=True)

        output = capsys.readouterr().out
        assert "Task 1" in output
        assert "Task 2" in output
        assert "[x]" in output


class TestIDSequence:
    """Tests to verify proper ID generation (no duplicates after remove)."""

    def test_id_sequence_after_remove(self, grpc_test_server, capsys):
        """Verify IDs don't reuse after remove."""
        tasks.add_task("Task 1")
        tasks.add_task("Task 2")
        tasks.add_task("Task 3")

        # Remove task 2
        tasks.remove_task(2)

        # Add new task - should get ID 4, not 3 (which would be a bug)
        tasks.add_task("Task 4")
        capsys.readouterr()  # clear output

        # Verify IDs
        tasks.list_tasks(show_all=True)
        output = capsys.readouterr().out

        # Should see tasks 1, 3, and 4
        assert "[ ] 1. Task 1" in output
        assert "[ ] 3. Task 3" in output
        assert "[ ] 4. Task 4" in output
        assert "Task 2" not in output
