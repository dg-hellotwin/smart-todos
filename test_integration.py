"""Integration tests for the complete gRPC stack."""

import pytest
import grpc
from concurrent import futures
from pathlib import Path

from generated import tasks_pb2_grpc
from service import TaskServiceServicer
from storage import TaskStorage
from client import TaskClient


@pytest.fixture
def grpc_server(tmp_path):
    """Start a test gRPC server with temporary storage."""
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

    address = f'localhost:{port}'
    yield address

    # Cleanup
    server.stop(grace=1)


@pytest.fixture
def client(grpc_server):
    """Create a client connected to the test server."""
    client = TaskClient(address=grpc_server)
    yield client
    client.close()


class TestFullWorkflow:
    """Tests for complete task management workflows."""

    def test_add_and_list_tasks(self, client):
        """Test adding tasks and listing them."""
        # Add tasks
        task1 = client.add_task("Buy milk")
        task2 = client.add_task("Write code")

        assert task1["id"] == 1
        assert task1["description"] == "Buy milk"
        assert task1["done"] is False

        assert task2["id"] == 2
        assert task2["description"] == "Write code"

        # List all tasks
        tasks, total, done = client.list_tasks(show_all=True)
        assert len(tasks) == 2
        assert total == 2
        assert done == 0

    def test_mark_done_workflow(self, client):
        """Test marking tasks as done and undone."""
        # Add task
        task = client.add_task("Test task")
        assert task["done"] is False

        # Mark done
        updated, found = client.mark_done(task["id"])
        assert found is True
        assert updated["done"] is True

        # Verify in list
        tasks, total, done = client.list_tasks(show_all=True)
        assert tasks[0]["done"] is True
        assert done == 1

        # Mark undone
        updated, found = client.mark_undone(task["id"])
        assert found is True
        assert updated["done"] is False

        # Verify
        tasks, total, done = client.list_tasks(show_all=True)
        assert tasks[0]["done"] is False
        assert done == 0

    def test_list_pending_only(self, client):
        """Test listing only pending tasks."""
        # Add tasks
        task1 = client.add_task("Task 1")
        task2 = client.add_task("Task 2")
        task3 = client.add_task("Task 3")

        # Mark one done
        client.mark_done(task2["id"])

        # List pending only
        tasks, total, done = client.list_tasks(show_all=False)
        assert len(tasks) == 2
        assert total == 3
        assert done == 1
        assert all(not t["done"] for t in tasks)

    def test_remove_task(self, client):
        """Test removing tasks."""
        # Add tasks
        task1 = client.add_task("Task 1")
        task2 = client.add_task("Task 2")

        # Remove first task
        found = client.remove_task(task1["id"])
        assert found is True

        # Verify
        tasks, total, done = client.list_tasks(show_all=True)
        assert len(tasks) == 1
        assert tasks[0]["id"] == task2["id"]

        # Try removing nonexistent task
        found = client.remove_task(999)
        assert found is False

    def test_clear_done(self, client):
        """Test clearing done tasks."""
        # Add tasks
        task1 = client.add_task("Task 1")
        task2 = client.add_task("Task 2")
        task3 = client.add_task("Task 3")

        # Mark some done
        client.mark_done(task1["id"])
        client.mark_done(task3["id"])

        # Clear done
        removed = client.clear_done()
        assert removed == 2

        # Verify
        tasks, total, done = client.list_tasks(show_all=True)
        assert len(tasks) == 1
        assert tasks[0]["id"] == task2["id"]


class TestIDSequence:
    """Tests for ID generation behavior."""

    def test_sequential_ids(self, client):
        """Test that IDs are generated sequentially."""
        task1 = client.add_task("Task 1")
        task2 = client.add_task("Task 2")
        task3 = client.add_task("Task 3")

        assert task1["id"] == 1
        assert task2["id"] == 2
        assert task3["id"] == 3

    def test_id_sequence_after_remove(self, client):
        """Test that IDs don't reuse after remove."""
        # Add 3 tasks
        task1 = client.add_task("Task 1")
        task2 = client.add_task("Task 2")
        task3 = client.add_task("Task 3")

        # Remove task 2
        client.remove_task(task2["id"])

        # Add another task - should get ID 4, not 3
        task4 = client.add_task("Task 4")
        assert task4["id"] == 4

        # Verify current tasks
        tasks, total, done = client.list_tasks(show_all=True)
        assert len(tasks) == 3
        task_ids = [t["id"] for t in tasks]
        assert task_ids == [1, 3, 4]

    def test_id_sequence_after_clear_done(self, client):
        """Test that IDs continue incrementing after clearing done tasks."""
        # Add 3 tasks, mark all done, clear
        client.add_task("Task 1")
        client.add_task("Task 2")
        client.add_task("Task 3")

        client.mark_done(1)
        client.mark_done(2)
        client.mark_done(3)

        client.clear_done()

        # Add new task - should be ID 4
        task4 = client.add_task("Task 4")
        assert task4["id"] == 4


class TestErrorHandling:
    """Tests for error handling."""

    def test_mark_done_nonexistent_task(self, client):
        """Test marking a nonexistent task as done."""
        task, found = client.mark_done(999)
        assert found is False
        assert task is None

    def test_mark_undone_nonexistent_task(self, client):
        """Test marking a nonexistent task as undone."""
        task, found = client.mark_undone(999)
        assert found is False
        assert task is None

    def test_remove_nonexistent_task(self, client):
        """Test removing a nonexistent task."""
        found = client.remove_task(999)
        assert found is False

    def test_clear_done_when_empty(self, client):
        """Test clearing done tasks when none exist."""
        removed = client.clear_done()
        assert removed == 0


class TestEmptyState:
    """Tests for operations on empty task list."""

    def test_list_empty(self, client):
        """Test listing when no tasks exist."""
        tasks, total, done = client.list_tasks(show_all=False)
        assert len(tasks) == 0
        assert total == 0
        assert done == 0

    def test_operations_on_empty_list(self, client):
        """Test various operations when no tasks exist."""
        # These should not crash
        client.mark_done(1)
        client.mark_undone(1)
        client.remove_task(1)
        removed = client.clear_done()
        assert removed == 0


class TestConcurrentClients:
    """Tests for multiple concurrent clients."""

    def test_multiple_clients_same_server(self, grpc_server):
        """Test multiple clients interacting with the same server."""
        # Create two clients
        client1 = TaskClient(address=grpc_server)
        client2 = TaskClient(address=grpc_server)

        try:
            # Client 1 adds task
            task1 = client1.add_task("From client 1")
            assert task1["id"] == 1

            # Client 2 adds task
            task2 = client2.add_task("From client 2")
            assert task2["id"] == 2

            # Both clients should see both tasks
            tasks1, total1, _ = client1.list_tasks(show_all=True)
            tasks2, total2, _ = client2.list_tasks(show_all=True)

            assert total1 == 2
            assert total2 == 2
            assert len(tasks1) == 2
            assert len(tasks2) == 2

            # Client 1 marks task done
            client1.mark_done(task1["id"])

            # Client 2 should see the change
            tasks2, _, done2 = client2.list_tasks(show_all=True)
            assert done2 == 1

        finally:
            client1.close()
            client2.close()


class TestTaskTimestamps:
    """Tests for task timestamp handling."""

    def test_task_has_created_timestamp(self, client):
        """Test that created tasks have timestamps."""
        task = client.add_task("Test task")

        assert "created" in task
        assert task["created"]  # Not empty

        # Should be ISO format datetime string
        from datetime import datetime
        created_dt = datetime.fromisoformat(task["created"])
        assert created_dt is not None
