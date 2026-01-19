#!/usr/bin/env python3
"""CLI task manager with gRPC backend."""

import argparse
import sys
import grpc
from client import TaskClient


def add_task(description: str) -> None:
    """Add a new task."""
    try:
        with TaskClient() as client:
            task = client.add_task(description)
            print(f"Added task #{task['id']}: {description}")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        print(f"Start the server with: make run-server", file=sys.stderr)
        sys.exit(1)


def list_tasks(show_all: bool = False) -> None:
    """List all tasks."""
    try:
        with TaskClient() as client:
            tasks, total, done = client.list_tasks(show_all=show_all)

            if not tasks:
                print("No tasks yet. Add one with: tasks.py add 'Your task'")
                return

            for task in tasks:
                status = "[x]" if task["done"] else "[ ]"
                print(f"{status} {task['id']}. {task['description']}")

            print(f"\n{done}/{total} completed")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        print(f"Start the server with: make run-server", file=sys.stderr)
        sys.exit(1)


def mark_done(task_id: int) -> None:
    """Mark a task as done."""
    try:
        with TaskClient() as client:
            task, found = client.mark_done(task_id)
            if found:
                print(f"Marked task #{task_id} as done: {task['description']}")
            else:
                print(f"Task #{task_id} not found")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        sys.exit(1)


def mark_undone(task_id: int) -> None:
    """Mark a task as not done."""
    try:
        with TaskClient() as client:
            task, found = client.mark_undone(task_id)
            if found:
                print(f"Marked task #{task_id} as not done")
            else:
                print(f"Task #{task_id} not found")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        sys.exit(1)


def remove_task(task_id: int) -> None:
    """Remove a task."""
    try:
        with TaskClient() as client:
            # Get task description before removing
            tasks, _, _ = client.list_tasks(show_all=True)
            task_to_remove = next((t for t in tasks if t["id"] == task_id), None)

            found = client.remove_task(task_id)
            if found:
                desc = task_to_remove["description"] if task_to_remove else "task"
                print(f"Removed task #{task_id}: {desc}")
            else:
                print(f"Task #{task_id} not found")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        sys.exit(1)


def clear_done() -> None:
    """Remove all completed tasks."""
    try:
        with TaskClient() as client:
            removed_count = client.clear_done()
            print(f"Cleared {removed_count} completed task(s)")
    except grpc.RpcError:
        print(f"Error: Unable to connect to task server. Is it running?", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Simple CLI task manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s add "Buy groceries"     Add a new task
  %(prog)s list                    Show pending tasks
  %(prog)s list --all              Show all tasks
  %(prog)s done 1                  Mark task #1 as done
  %(prog)s undone 1                Mark task #1 as not done
  %(prog)s remove 1                Remove task #1
  %(prog)s clear                   Remove all done tasks
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # add
    add_parser = subparsers.add_parser("add", help="Add a new task")
    add_parser.add_argument("description", help="Task description")

    # list
    list_parser = subparsers.add_parser("list", help="List tasks")
    list_parser.add_argument("--all", "-a", action="store_true", help="Show all tasks")

    # done
    done_parser = subparsers.add_parser("done", help="Mark task as done")
    done_parser.add_argument("id", type=int, help="Task ID")

    # undone
    undone_parser = subparsers.add_parser("undone", help="Mark task as not done")
    undone_parser.add_argument("id", type=int, help="Task ID")

    # remove
    remove_parser = subparsers.add_parser("remove", help="Remove a task")
    remove_parser.add_argument("id", type=int, help="Task ID")

    # clear
    subparsers.add_parser("clear", help="Remove all done tasks")

    args = parser.parse_args()

    if args.command == "add":
        add_task(args.description)
    elif args.command == "list":
        list_tasks(show_all=args.all)
    elif args.command == "done":
        mark_done(args.id)
    elif args.command == "undone":
        mark_undone(args.id)
    elif args.command == "remove":
        remove_task(args.id)
    elif args.command == "clear":
        clear_done()
    else:
        # Default: show list
        list_tasks()


if __name__ == "__main__":
    main()
