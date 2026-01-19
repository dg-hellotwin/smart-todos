# Using grpcurl with Smart Todos

`grpcurl` is a command-line tool for interacting with gRPC servers, similar to `curl` for HTTP APIs.

## Prerequisites

The server must be running with reflection enabled (already configured):

```bash
make run-server
```

## Basic Commands

### List available services

```bash
grpcurl -plaintext localhost:50051 list
```

Output:
```
grpc.reflection.v1alpha.ServerReflection
tasks.TaskService
```

### List methods in TaskService

```bash
grpcurl -plaintext localhost:50051 list tasks.TaskService
```

Output:
```
tasks.TaskService.AddTask
tasks.TaskService.ClearDone
tasks.TaskService.ListTasks
tasks.TaskService.MarkDone
tasks.TaskService.MarkUndone
tasks.TaskService.RemoveTask
```

## Task Operations

### Add a task

```bash
grpcurl -plaintext -d '{"description": "Buy groceries"}' \
  localhost:50051 tasks.TaskService/AddTask
```

Response:
```json
{
  "task": {
    "id": 10,
    "description": "Buy groceries",
    "created": "2026-01-19T15:37:13.588630Z"
  }
}
```

### List all tasks

```bash
grpcurl -plaintext -d '{"show_all": true}' \
  localhost:50051 tasks.TaskService/ListTasks
```

### List only pending tasks (default)

```bash
grpcurl -plaintext -d '{}' \
  localhost:50051 tasks.TaskService/ListTasks
```

### Mark task as done

```bash
grpcurl -plaintext -d '{"task_id": 10}' \
  localhost:50051 tasks.TaskService/MarkDone
```

Response:
```json
{
  "task": {
    "id": 10,
    "description": "Buy groceries",
    "done": true,
    "created": "2026-01-19T15:37:13.588630Z"
  },
  "found": true
}
```

### Mark task as not done

```bash
grpcurl -plaintext -d '{"task_id": 10}' \
  localhost:50051 tasks.TaskService/MarkUndone
```

### Remove a task

```bash
grpcurl -plaintext -d '{"task_id": 10}' \
  localhost:50051 tasks.TaskService/RemoveTask
```

Response:
```json
{
  "found": true
}
```

### Clear all done tasks

```bash
grpcurl -plaintext -d '{}' \
  localhost:50051 tasks.TaskService/ClearDone
```

Response:
```json
{
  "removed_count": 3
}
```

## Pretty Printing

Use `jq` for better formatting:

```bash
grpcurl -plaintext -d '{"show_all": true}' \
  localhost:50051 tasks.TaskService/ListTasks | jq
```

## Testing from Files

Save request data to a file:

```bash
echo '{"description": "Task from file"}' > request.json
grpcurl -plaintext -d @request.json \
  localhost:50051 tasks.TaskService/AddTask
```

## Error Handling

If task not found:

```bash
grpcurl -plaintext -d '{"task_id": 999}' \
  localhost:50051 tasks.TaskService/MarkDone
```

Response:
```json
{
  "task": {},
  "found": false
}
```

## Tips

- `-plaintext`: Use unencrypted connection (for development)
- `-d`: Provide request data as JSON
- `-d @file.json`: Read request from file
- `| jq`: Pretty print JSON output
- Add `-v`: Verbose output for debugging

## Compare with CLI

The same operations using the CLI:

```bash
# grpcurl
grpcurl -plaintext -d '{"description": "Buy milk"}' \
  localhost:50051 tasks.TaskService/AddTask

# CLI
./tasks.py add "Buy milk"
```

Both interact with the same gRPC server!
