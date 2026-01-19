# Smart Todos - Task Manager with gRPC

CLI task manager with gRPC client-server architecture.

## Quick Start

```bash
# 1. Install dependencies (requires uv)
make venv

# 2. Start the gRPC server
make run-server

# 3. Use the CLI (in another terminal)
./tasks.py add "Buy groceries"
./tasks.py list
./tasks.py done 1
```

## Features

- ✅ gRPC client-server architecture
- ✅ Proper ID management (no ID collisions after remove)
- ✅ Auto-migration from old format
- ✅ Fast dependency installation with `uv` (~11ms vs ~3-5s with pip)
- ✅ 67 comprehensive tests (unit + integration + CLI)

## Using grpcurl

You can also interact with the server directly using `grpcurl`:

```bash
# List all tasks
grpcurl -plaintext -d '{"show_all": true}' \
  localhost:50051 tasks.TaskService/ListTasks

# Add a task
grpcurl -plaintext -d '{"description": "Buy milk"}' \
  localhost:50051 tasks.TaskService/AddTask
```

See [GRPCURL.md](./GRPCURL.md) for complete grpcurl documentation.

## Development

See [CLAUDE.md](./CLAUDE.md) for detailed architecture and development info.
