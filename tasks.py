#!/usr/bin/env python3
"""Simple CLI task manager with file persistence."""

import argparse
import json
from pathlib import Path
from datetime import datetime

TASKS_FILE = Path(__file__).parent / "tasks.json"


def load_tasks() -> list[dict]:
    """Load tasks from JSON file."""
    if not TASKS_FILE.exists():
        return []
    with open(TASKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_tasks(tasks: list[dict]) -> None:
    """Save tasks to JSON file."""
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)


def add_task(description: str) -> None:
    """Add a new task."""
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "description": description,
        "done": False,
        "created": datetime.now().isoformat(),
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Added task #{task['id']}: {description}")


def list_tasks(show_all: bool = False) -> None:
    """List all tasks."""
    tasks = load_tasks()
    if not tasks:
        print("No tasks yet. Add one with: tasks.py add 'Your task'")
        return

    for task in tasks:
        if not show_all and task["done"]:
            continue
        status = "[x]" if task["done"] else "[ ]"
        print(f"{status} {task['id']}. {task['description']}")

    done_count = sum(1 for t in tasks if t["done"])
    print(f"\n{done_count}/{len(tasks)} completed")


def mark_done(task_id: int) -> None:
    """Mark a task as done."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            save_tasks(tasks)
            print(f"Marked task #{task_id} as done: {task['description']}")
            return
    print(f"Task #{task_id} not found")


def mark_undone(task_id: int) -> None:
    """Mark a task as not done."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = False
            save_tasks(tasks)
            print(f"Marked task #{task_id} as not done")
            return
    print(f"Task #{task_id} not found")


def remove_task(task_id: int) -> None:
    """Remove a task."""
    tasks = load_tasks()
    for i, task in enumerate(tasks):
        if task["id"] == task_id:
            removed = tasks.pop(i)
            save_tasks(tasks)
            print(f"Removed task #{task_id}: {removed['description']}")
            return
    print(f"Task #{task_id} not found")


def clear_done() -> None:
    """Remove all completed tasks."""
    tasks = load_tasks()
    remaining = [t for t in tasks if not t["done"]]
    removed_count = len(tasks) - len(remaining)
    save_tasks(remaining)
    print(f"Cleared {removed_count} completed task(s)")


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
