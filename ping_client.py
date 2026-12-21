import argparse
import socket
import time
from protocol import DEFAULT_HOST, DEFAULT_PORT, check_port, send_line, recv_line


def run_ping(host, port, timeout):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)

    try:
        start = time.time()
        sock.connect((host, port))
        send_line(sock, "PING")
        reply = recv_line(sock)
        elapsed_ms = (time.time() - start) * 1000

        if reply == "PONG|OK":
            print("Host", host + ":" + str(port), "is Reachable (time=" + str(round(elapsed_ms, 2)) + " ms)")
        else:
            print("No valid response from", host + ":" + str(port), "-> received:", reply)

    except socket.timeout:
        print("No response: Connection timed out after", timeout, "seconds.")
    except ConnectionRefusedError:
        print("Connection refused by", host + ":" + str(port))
    except socket.gaierror:
        print("Invalid host address:", host)
    except OSError as error:
        print("Network error:", error)
    finally:
        sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TCP Reachability Ping Client")
    parser.add_argument("--host", dest="host", default=DEFAULT_HOST, help="Target server IP")
    parser.add_argument("--port", dest="port", default=str(DEFAULT_PORT), help="Target server port")
    parser.add_argument("--timeout", dest="timeout", default="3.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        try:
            timeout_val = float(params.timeout)
            run_ping(params.host, valid_port, timeout_val)
        except ValueError:
            print("Error: Timeout must be a number.")