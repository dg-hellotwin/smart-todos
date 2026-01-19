"""gRPC client library for task management."""

import grpc
from datetime import datetime

from generated import tasks_pb2, tasks_pb2_grpc
import config


class TaskClient:
    """Client for the Task Manager gRPC service."""

    def __init__(self, address: str = None):
        """Initialize the client.

        Args:
            address: gRPC server address (default: from config)
        """
        self.address = address or config.GRPC_ADDRESS
        self.channel = grpc.insecure_channel(self.address)
        self.stub = tasks_pb2_grpc.TaskServiceStub(self.channel)

    def close(self):
        """Close the gRPC channel."""
        self.channel.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, *args):
        """Context manager exit."""
        self.close()

    def _pb_to_dict(self, task_pb) -> dict:
        """Convert protobuf Task to dict.

        Args:
            task_pb: Task protobuf message

        Returns:
            Task dictionary
        """
        return {
            "id": task_pb.id,
            "description": task_pb.description,
            "done": task_pb.done,
            "created": task_pb.created.ToDatetime().isoformat()
        }

    def add_task(self, description: str) -> dict:
        """Add a new task.

        Args:
            description: Task description

        Returns:
            The created task as a dict

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.AddTaskRequest(description=description)
        response = self.stub.AddTask(request)
        return self._pb_to_dict(response.task)

    def list_tasks(self, show_all: bool = False) -> tuple[list[dict], int, int]:
        """List tasks.

        Args:
            show_all: If True, show all tasks; if False, only pending tasks

        Returns:
            Tuple of (tasks list, total_count, done_count)

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.ListTasksRequest(show_all=show_all)
        response = self.stub.ListTasks(request)

        tasks = [self._pb_to_dict(t) for t in response.tasks]
        return tasks, response.total_count, response.done_count

    def mark_done(self, task_id: int) -> tuple[dict | None, bool]:
        """Mark a task as done.

        Args:
            task_id: The task ID to mark

        Returns:
            Tuple of (task dict or None, found flag)

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.MarkDoneRequest(task_id=task_id)
        response = self.stub.MarkDone(request)

        if response.found:
            return self._pb_to_dict(response.task), True
        else:
            return None, False

    def mark_undone(self, task_id: int) -> tuple[dict | None, bool]:
        """Mark a task as not done.

        Args:
            task_id: The task ID to mark

        Returns:
            Tuple of (task dict or None, found flag)

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.MarkUndoneRequest(task_id=task_id)
        response = self.stub.MarkUndone(request)

        if response.found:
            return self._pb_to_dict(response.task), True
        else:
            return None, False

    def remove_task(self, task_id: int) -> bool:
        """Remove a task.

        Args:
            task_id: The task ID to remove

        Returns:
            True if task was found and removed, False otherwise

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.RemoveTaskRequest(task_id=task_id)
        response = self.stub.RemoveTask(request)
        return response.found

    def clear_done(self) -> int:
        """Clear all done tasks.

        Returns:
            Number of tasks removed

        Raises:
            grpc.RpcError: If the RPC fails
        """
        request = tasks_pb2.ClearDoneRequest()
        response = self.stub.ClearDone(request)
        return response.removed_count
