"""Configuration settings for the task manager gRPC server and client."""

import os
from pathlib import Path

# gRPC server configuration
GRPC_HOST = os.getenv("TASKS_GRPC_HOST", "localhost")
GRPC_PORT = int(os.getenv("TASKS_GRPC_PORT", "50051"))
GRPC_ADDRESS = f"{GRPC_HOST}:{GRPC_PORT}"

# Storage configuration
TASKS_FILE = Path(os.getenv("TASKS_FILE", str(Path(__file__).parent / "tasks.json")))
