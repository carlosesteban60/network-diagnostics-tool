import socket

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5050
BUFFER_SIZE = 1024


def check_port(port_value):
    try:
        port = int(port_value)
    except ValueError:
        print("Error: Port must be an integer.")
        return None

    if port < 1 or port > 65535:
        print("Error: Port must be between 1 and 65535.")
        return None

    return port


def send_line(sock, message):
    data = (message + "\n").encode("utf-8")
    sock.sendall(data)


def recv_line(sock):
    chunks = []
    while True:
        byte_data = sock.recv(1)
        if not byte_data:
            break
        if byte_data == b"\n":
            break
        chunks.append(byte_data)
    return b"".join(chunks).decode("utf-8", errors="ignore").strip()