.PHONY: proto test run-server clean venv sync

PYTHON = ./.venv/bin/python3
PYTEST = ./.venv/bin/pytest

# Create venv and install dependencies using uv (much faster than pip)
venv:
	test -d .venv || uv venv .venv
	uv pip install grpcio grpcio-tools grpcio-reflection protobuf pytest

# Sync dependencies from pyproject.toml
sync:
	test -d .venv || uv venv .venv
	uv pip sync pyproject.toml

proto: venv
	mkdir -p generated
	touch generated/__init__.py
	$(PYTHON) -m grpc_tools.protoc \
		-I./protos \
		--python_out=./generated \
		--grpc_python_out=./generated \
		./protos/tasks.proto
	sed -i 's/^import tasks_pb2/from . import tasks_pb2/' generated/tasks_pb2_grpc.py

test: proto
	$(PYTEST) -v

run-server: proto
	$(PYTHON) server.py

clean:
	rm -rf generated/
	rm -f tasks.json.backup.*
