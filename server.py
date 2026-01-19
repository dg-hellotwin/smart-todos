#!/usr/bin/env python3
"""gRPC server for task management."""

import grpc
from grpc_reflection.v1alpha import reflection
from concurrent import futures
import signal
import sys

from generated import tasks_pb2, tasks_pb2_grpc
from service import TaskServiceServicer
from storage import TaskStorage
import config


def serve():
    """Start the gRPC server."""
    # Initialize storage
    storage = TaskStorage(config.TASKS_FILE)
    print(f"Using tasks file: {config.TASKS_FILE}")

    # Create server
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    tasks_pb2_grpc.add_TaskServiceServicer_to_server(
        TaskServiceServicer(storage), server
    )

    # Enable reflection for grpcurl
    SERVICE_NAMES = (
        tasks_pb2.DESCRIPTOR.services_by_name['TaskService'].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(SERVICE_NAMES, server)

    # Bind to address
    server.add_insecure_port(config.GRPC_ADDRESS)

    # Start server
    server.start()
    print(f"Task Manager gRPC server started on {config.GRPC_ADDRESS}")
    print("Press Ctrl+C to stop")

    # Handle graceful shutdown
    def handle_sigterm(*_):
        print("\nShutting down server...")
        server.stop(grace=5)
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sigterm)
    signal.signal(signal.SIGTERM, handle_sigterm)

    # Wait for termination
    server.wait_for_termination()


if __name__ == "__main__":
    serve()

