# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a CLI task manager with a gRPC client-server architecture. The CLI (`tasks.py`) is a lightweight wrapper over a gRPC client that communicates with a backend server. Tasks are persisted to `tasks.json` with proper ID management (auto-incrementing IDs that never reuse after deletion).

## Development Commands

### Initial Setup
The project uses `uv` for fast dependency management:

```bash
# Install dependencies (uses uv, much faster than pip)
make venv
```

### Building Proto Definitions
```bash
# Generate Python code from proto definitions
make proto
```

### Running the Server
```bash
# Start the gRPC server (required before using CLI)
make run-server

# Or manually
./.venv/bin/python3 server.py
```

### Using the CLI
The CLI requires the server to be running. Open a second terminal:

```bash
# Make the script executable (if needed)
chmod +x tasks.py

# Run directly
./tasks.py [command]

# Or via Python
./.venv/bin/python3 tasks.py [command]
```

### Testing
```bash
# Run all tests (includes unit and integration tests)
make test

# Or manually with pytest
./.venv/bin/pytest -v

# Run specific test file
./.venv/bin/pytest test_storage.py -v     # Storage layer tests
./.venv/bin/pytest test_service.py -v     # Service layer tests
./.venv/bin/pytest test_integration.py -v # Integration tests
./.venv/bin/pytest test_tasks.py -v       # CLI tests

# Run a specific test class or function
./.venv/bin/pytest test_tasks.py::TestAddTask
./.venv/bin/pytest test_tasks.py::TestAddTask::test_add_task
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

This project follows a layered gRPC client-server architecture:

### Core Components

**protos/tasks.proto** - gRPC service definitions:
- Defines `Task` message and all RPC methods
- Uses `google.protobuf.Timestamp` for created field

**generated/** - Auto-generated gRPC code (gitignored):
- `tasks_pb2.py` - Protobuf message classes
- `tasks_pb2_grpc.py` - gRPC service stubs

**storage.py** - File-based persistence layer:
- `TaskStorage` class manages `tasks.json` with proper ID tracking
- Auto-increments `max_id` to prevent ID reuse after deletion
- Auto-migrates old format `[tasks]` to new format `{"max_id": N, "tasks": [...]}`

**service.py** - gRPC service implementation:
- `TaskServiceServicer` implements all RPC methods
- Converts between storage dicts and protobuf messages
- Uses injected `TaskStorage` instance

**server.py** - gRPC server runner:
- Configurable via environment variables (`TASKS_GRPC_HOST`, `TASKS_GRPC_PORT`)
- Graceful shutdown handling
- Default: `localhost:50051`

**client.py** - gRPC client library:
- `TaskClient` class wraps gRPC stub with context manager
- Converts protobuf messages to/from dicts for easy CLI usage
- Handles all RPC calls with proper error propagation

**tasks.py** - CLI wrapper over gRPC client:
- Maintains original CLI interface for backward compatibility
- All operations delegate to `TaskClient`
- Clear error messages when server is not running
- CLI argument parsing using argparse (unchanged)

**config.py** - Configuration management:
- Centralizes server address and file paths
- Configurable via environment variables

**pyproject.toml** - Modern Python project configuration:
- Defines project metadata and dependencies
- Used by `uv` for fast dependency installation

**migrate_tasks.py** - Migration utility:
- Converts old `tasks.json` format to new format with `max_id`
- Creates timestamped backups before migration

### Test Suite

**test_storage.py** - Storage layer unit tests (25 tests):
- Tests ID generation, especially after remove operations
- Tests auto-migration from old format
- Tests persistence across reloads

**test_service.py** - Service layer unit tests (13 tests):
- Uses mocked storage
- Tests all RPC method implementations
- Tests protobuf conversion

**test_integration.py** - Integration tests (16 tests):
- Spins up real gRPC server with temporary storage
- Tests full client-server communication
- Tests concurrent clients
- Tests critical ID sequence behavior

**test_tasks.py** - CLI tests (13 tests):
- Adapted to use gRPC test server
- Tests maintain original behavior expectations
- Verifies CLI output and functionality

### Data Model

**Storage format (tasks.json):**
```json
{
  "max_id": 7,
  "tasks": [
    {
      "id": 1,
      "description": "Task description",
      "done": false,
      "created": "2025-01-16T12:00:00"
    }
  ]
}
```

**Critical: ID Management**
- `max_id` tracks the highest ID ever assigned
- New tasks get `max_id + 1`, then `max_id` increments
- `max_id` never decrements, even after remove or clear operations
- This prevents ID collisions (old bug: `len(tasks) + 1` could reuse IDs)

### File Persistence

- `tasks.json` stores all tasks (gitignored)
- `tasks.json.backup.*` created by migration script (gitignored)
- `TASKS_FILE` configurable via `config.py` / environment variable
- Tests use `tmp_path` fixtures with isolated storage files

## Testing Approach

- **Multi-tier testing**: Unit tests (storage, service) + Integration tests + CLI tests
- **Test isolation**: Each test runs with temporary storage and random free port
- **Fixture hierarchy**: `grpc_test_server` fixture starts server and configures client
- Tests verify both functionality and console output using `capsys`
- Each test class focuses on specific functionality
- Special focus on ID generation edge cases (remove, clear_done)