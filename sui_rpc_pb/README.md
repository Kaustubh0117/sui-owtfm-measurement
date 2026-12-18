Python stubs generated from the Sui gRPC protobuf schema (https://github.com/MystenLabs/sui-apis,
proto/sui/rpc/v2, Apache-2.0). Regenerate with:

    git clone --depth 1 https://github.com/MystenLabs/sui-apis.git
    python -m grpc_tools.protoc -I sui-apis/proto --python_out=. --grpc_python_out=. \
        $(find sui-apis/proto/sui/rpc/v2 -name "*.proto")

Needs: grpcio, protobuf, googleapis-common-protos.
