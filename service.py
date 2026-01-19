"""gRPC service implementation for task management."""

from datetime import datetime
from google.protobuf.timestamp_pb2 import Timestamp

from generated import tasks_pb2, tasks_pb2_grpc
from storage import TaskStorage


class TaskServiceServicer(tasks_pb2_grpc.TaskServiceServicer):
    """Implementation of the TaskService gRPC service."""

    def __init__(self, storage: TaskStorage):
        """Initialize the service with a storage backend.

        Args:
            storage: TaskStorage instance for persistence
        """
        self.storage = storage

    def _dict_to_pb(self, task_dict: dict) -> tasks_pb2.Task:
        """Convert a task dict to protobuf Task message.

        Args:
            task_dict: Task dictionary from storage

        Returns:
            Task protobuf message
        """
        timestamp = Timestamp()
        created_dt = datetime.fromisoformat(task_dict["created"])
        timestamp.FromDatetime(created_dt)

        return tasks_pb2.Task(
            id=task_dict["id"],
            description=task_dict["description"],
            done=task_dict["done"],
            created=timestamp
        )

    def AddTask(self, request, context):
        """Add a new task.

        Args:
            request: AddTaskRequest with description
            context: gRPC context

        Returns:
            AddTaskResponse with the created task
        """
        task = self.storage.add_task(request.description, datetime.now())
        return tasks_pb2.AddTaskResponse(task=self._dict_to_pb(task))

    def ListTasks(self, request, context):
        """List tasks.

        Args:
            request: ListTasksRequest with show_all flag
            context: gRPC context

        Returns:
            ListTasksResponse with tasks and statistics
        """
        tasks = self.storage.list_tasks()

        # Filter if show_all is False
        if not request.show_all:
            tasks = [t for t in tasks if not t["done"]]

        total, done = self.storage.get_stats()

        return tasks_pb2.ListTasksResponse(
            tasks=[self._dict_to_pb(t) for t in tasks],
            total_count=total,
            done_count=done
        )

    def MarkDone(self, request, context):
        """Mark a task as done.

        Args:
            request: MarkDoneRequest with task_id
            context: gRPC context

        Returns:
            MarkDoneResponse with the updated task and found flag
        """
        task = self.storage.mark_done(request.task_id)

        if task:
            return tasks_pb2.MarkDoneResponse(
                task=self._dict_to_pb(task),
                found=True
            )
        else:
            return tasks_pb2.MarkDoneResponse(
                task=tasks_pb2.Task(),  # Empty task
                found=False
            )

    def MarkUndone(self, request, context):
        """Mark a task as not done.

        Args:
            request: MarkUndoneRequest with task_id
            context: gRPC context

        Returns:
            MarkUndoneResponse with the updated task and found flag
        """
        task = self.storage.mark_undone(request.task_id)

        if task:
            return tasks_pb2.MarkUndoneResponse(
                task=self._dict_to_pb(task),
                found=True
            )
        else:
            return tasks_pb2.MarkUndoneResponse(
                task=tasks_pb2.Task(),  # Empty task
                found=False
            )

    def RemoveTask(self, request, context):
        """Remove a task.

        Args:
            request: RemoveTaskRequest with task_id
            context: gRPC context

        Returns:
            RemoveTaskResponse with found flag
        """
        found = self.storage.remove_task(request.task_id)
        return tasks_pb2.RemoveTaskResponse(found=found)

    def ClearDone(self, request, context):
        """Clear all done tasks.

        Args:
            request: ClearDoneRequest (empty)
            context: gRPC context

        Returns:
            ClearDoneResponse with count of removed tasks
        """
        removed_count = self.storage.clear_done()
        return tasks_pb2.ClearDoneResponse(removed_count=removed_count)
