# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a simple CLI task manager written in Python with file-based persistence. Tasks are stored in `tasks.json` in the project root.

## Development Commands

### Running the Application
```bash
# Make the script executable (if needed)
chmod +x tasks.py

# Run directly
./tasks.py [command]

# Or via Python
python3 tasks.py [command]
```

### Testing
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest test_tasks.py

# Run a specific test class or function
pytest test_tasks.py::TestAddTask
pytest test_tasks.py::TestAddTask::test_add_task
```

### Common Task Manager Commands
```bash
./tasks.py add "Task description"    # Add a new task
./tasks.py list                      # Show pending tasks
./tasks.py list --all                # Show all tasks (including done)
./tasks.py done 1                    # Mark task #1 as done
./tasks.py undone 1                  # Mark task #1 as not done
./tasks.py remove 1                  # Remove task #1
./tasks.py clear                     # Remove all completed tasks
```

## Architecture

### Core Components

**tasks.py** - Main application file containing:
- `load_tasks()` / `save_tasks()` - JSON persistence layer
- Task operations: `add_task()`, `mark_done()`, `mark_undone()`, `remove_task()`, `clear_done()`, `list_tasks()`
- CLI argument parsing using argparse

**test_tasks.py** - Comprehensive unit tests using pytest:
- Uses `pytest.fixture` with `tmp_path` and `monkeypatch` to isolate tests with temporary task files
- Test classes organized by functionality: `TestLoadSaveTasks`, `TestAddTask`, `TestMarkDone`, etc.

### Data Model

Tasks are stored as JSON objects with the following structure:
```json
{
  "id": 1,
  "description": "Task description",
  "done": false,
  "created": "2025-01-16T12:00:00"
}
```

### File Persistence

- `tasks.json` is gitignored and stores all tasks
- The `TASKS_FILE` constant in `tasks.py` can be monkeypatched in tests for isolation

## Testing Approach

- All tests use temporary files via the `temp_tasks_file` fixture to avoid affecting actual task data
- Tests verify both functionality and console output using `capsys` fixture
- Each test class focuses on a specific operation