"""gRPC channel settings shared by the gateway server and its clients.

A response carries every model call made for the task (prompts and replies),
so it can pass gRPC's 4 MB default; both ends allow 64 MB.
"""
MAX_MESSAGE = 64 * 1024 * 1024
CHANNEL_OPTIONS = [("grpc.max_send_message_length", MAX_MESSAGE), ("grpc.max_receive_message_length", MAX_MESSAGE)]
