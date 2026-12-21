import argparse
import socket
from protocol import DEFAULT_HOST, DEFAULT_PORT, check_port, send_line, recv_line


def run_stats(host, port, timeout):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)

    try:
        sock.connect((host, port))
        send_line(sock, "STATS")
        reply = recv_line(sock)
        parts = reply.split("|")

        if len(parts) == 3 and parts[0] == "STATS_REPLY":
            print("Server:", host + ":" + str(port))
            print("Uptime:", parts[1], "seconds")
            print("Completed Requests:", parts[2])
        else:
            print("Unexpected server response:", reply)

    except socket.timeout:
        print("Stats request timed out.")
    except OSError as error:
        print("Connection error:", error)
    finally:
        sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TCP Server Statistics Client")
    parser.add_argument("--host", dest="host", default=DEFAULT_HOST, help="Target server IP")
    parser.add_argument("--port", dest="port", default=str(DEFAULT_PORT), help="Target server port")
    parser.add_argument("--timeout", dest="timeout", default="3.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        try:
            timeout_val = float(params.timeout)
            run_stats(params.host, valid_port, timeout_val)
        except ValueError:
            print("Error: Timeout must be a number.")