"""Unit tests for the gRPC service layer."""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock
from google.protobuf.timestamp_pb2 import Timestamp

from generated import tasks_pb2
from service import TaskServiceServicer
from storage import TaskStorage


@pytest.fixture
def mock_storage():
    """Create a mock storage object."""
    return Mock(spec=TaskStorage)


@pytest.fixture
def service(mock_storage):
    """Create a service instance with mock storage."""
    return TaskServiceServicer(mock_storage)


@pytest.fixture
def mock_context():
    """Create a mock gRPC context."""
    return MagicMock()


class TestAddTask:
    """Tests for AddTask RPC."""

    def test_add_task(self, service, mock_storage, mock_context):
        """Test adding a task through the service."""
        # Setup mock
        created = datetime(2025, 1, 1, 12, 0, 0)
        mock_storage.add_task.return_value = {
            "id": 1,
            "description": "Test task",
            "done": False,
            "created": created.isoformat()
        }

        # Make request
        request = tasks_pb2.AddTaskRequest(description="Test task")
        response = service.AddTask(request, mock_context)

        # Verify
        mock_storage.add_task.assert_called_once()
        assert response.task.id == 1
        assert response.task.description == "Test task"
        assert response.task.done is False


class TestListTasks:
    """Tests for ListTasks RPC."""

    def test_list_all_tasks(self, service, mock_storage, mock_context):
        """Test listing all tasks."""
        created = datetime(2025, 1, 1, 12, 0, 0)
        mock_storage.list_tasks.return_value = [
            {"id": 1, "description": "Task 1", "done": False, "created": created.isoformat()},
            {"id": 2, "description": "Task 2", "done": True, "created": created.isoformat()},
        ]
        mock_storage.get_stats.return_value = (2, 1)

        request = tasks_pb2.ListTasksRequest(show_all=True)
        response = service.ListTasks(request, mock_context)

        assert len(response.tasks) == 2
        assert response.total_count == 2
        assert response.done_count == 1

    def test_list_pending_tasks_only(self, service, mock_storage, mock_context):
        """Test listing only pending tasks."""
        created = datetime(2025, 1, 1, 12, 0, 0)
        mock_storage.list_tasks.return_value = [
            {"id": 1, "description": "Task 1", "done": False, "created": created.isoformat()},
            {"id": 2, "description": "Task 2", "done": True, "created": created.isoformat()},
            {"id": 3, "description": "Task 3", "done": False, "created": created.isoformat()},
        ]
        mock_storage.get_stats.return_value = (3, 1)

        request = tasks_pb2.ListTasksRequest(show_all=False)
        response = service.ListTasks(request, mock_context)

        # Should only return pending tasks
        assert len(response.tasks) == 2
        assert all(not t.done for t in response.tasks)
        # Stats should still show totals
        assert response.total_count == 3
        assert response.done_count == 1

    def test_list_empty(self, service, mock_storage, mock_context):
        """Test listing when no tasks exist."""
        mock_storage.list_tasks.return_value = []
        mock_storage.get_stats.return_value = (0, 0)

        request = tasks_pb2.ListTasksRequest(show_all=False)
        response = service.ListTasks(request, mock_context)

        assert len(response.tasks) == 0
        assert response.total_count == 0
        assert response.done_count == 0


class TestMarkDone:
    """Tests for MarkDone RPC."""

    def test_mark_existing_task_done(self, service, mock_storage, mock_context):
        """Test marking an existing task as done."""
        created = datetime(2025, 1, 1, 12, 0, 0)
        mock_storage.mark_done.return_value = {
            "id": 1,
            "description": "Task 1",
            "done": True,
            "created": created.isoformat()
        }

        request = tasks_pb2.MarkDoneRequest(task_id=1)
        response = service.MarkDone(request, mock_context)

        assert response.found is True
        assert response.task.id == 1
        assert response.task.done is True

    def test_mark_nonexistent_task_done(self, service, mock_storage, mock_context):
        """Test marking a nonexistent task as done."""
        mock_storage.mark_done.return_value = None

        request = tasks_pb2.MarkDoneRequest(task_id=999)
        response = service.MarkDone(request, mock_context)

        assert response.found is False


class TestMarkUndone:
    """Tests for MarkUndone RPC."""

    def test_mark_existing_task_undone(self, service, mock_storage, mock_context):
        """Test marking an existing task as undone."""
        created = datetime(2025, 1, 1, 12, 0, 0)
        mock_storage.mark_undone.return_value = {
            "id": 1,
            "description": "Task 1",
            "done": False,
            "created": created.isoformat()
        }

        request = tasks_pb2.MarkUndoneRequest(task_id=1)
        response = service.MarkUndone(request, mock_context)

        assert response.found is True
        assert response.task.id == 1
        assert response.task.done is False

    def test_mark_nonexistent_task_undone(self, service, mock_storage, mock_context):
        """Test marking a nonexistent task as undone."""
        mock_storage.mark_undone.return_value = None

        request = tasks_pb2.MarkUndoneRequest(task_id=999)
        response = service.MarkUndone(request, mock_context)

        assert response.found is False


class TestRemoveTask:
    """Tests for RemoveTask RPC."""

    def test_remove_existing_task(self, service, mock_storage, mock_context):
        """Test removing an existing task."""
        mock_storage.remove_task.return_value = True

        request = tasks_pb2.RemoveTaskRequest(task_id=1)
        response = service.RemoveTask(request, mock_context)

        assert response.found is True
        mock_storage.remove_task.assert_called_once_with(1)

    def test_remove_nonexistent_task(self, service, mock_storage, mock_context):
        """Test removing a nonexistent task."""
        mock_storage.remove_task.return_value = False

        request = tasks_pb2.RemoveTaskRequest(task_id=999)
        response = service.RemoveTask(request, mock_context)

        assert response.found is False


class TestClearDone:
    """Tests for ClearDone RPC."""

    def test_clear_done_tasks(self, service, mock_storage, mock_context):
        """Test clearing done tasks."""
        mock_storage.clear_done.return_value = 3

        request = tasks_pb2.ClearDoneRequest()
        response = service.ClearDone(request, mock_context)

        assert response.removed_count == 3
        mock_storage.clear_done.assert_called_once()

    def test_clear_done_when_none_done(self, service, mock_storage, mock_context):
        """Test clearing when no tasks are done."""
        mock_storage.clear_done.return_value = 0

        request = tasks_pb2.ClearDoneRequest()
        response = service.ClearDone(request, mock_context)

        assert response.removed_count == 0


class TestDictToPb:
    """Tests for _dict_to_pb helper method."""

    def test_convert_task_dict_to_pb(self, service):
        """Test converting task dict to protobuf message."""
        created = datetime(2025, 1, 1, 12, 0, 0)
        task_dict = {
            "id": 1,
            "description": "Test task",
            "done": True,
            "created": created.isoformat()
        }

        pb_task = service._dict_to_pb(task_dict)

        assert pb_task.id == 1
        assert pb_task.description == "Test task"
        assert pb_task.done is True
        assert pb_task.created.ToDatetime() == created
