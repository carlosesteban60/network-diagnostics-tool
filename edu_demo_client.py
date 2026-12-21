import argparse
import socket
from protocol import DEFAULT_HOST, DEFAULT_PORT, check_port, send_line, recv_line

AUTHORIZED_LAB_HOSTS = ["127.0.0.1", "localhost"]


def run_educational_demo(host, port, timeout):
    # Enforce authorized laboratory scope before opening any socket
    if host not in AUTHORIZED_LAB_HOSTS:
        print("ABORTED: Controlled educational demo is restricted to authorized lab hosts:", AUTHORIZED_LAB_HOSTS)
        return

    print("=== Controlled Educational Security Demonstration ===")
    print("Target Lab Server:", host + ":" + str(port))

    steps = [
        ("HELLO_LAB", "Simulated_Educational_Beacon_Check"),
        ("CHECK_ENV", "Safe_Host_Environment_Query")
    ]

    for sim_type, note in steps:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            sock.connect((host, port))
            send_line(sock, "SIM_PAYLOAD|" + sim_type + "|" + note)
            reply = recv_line(sock)
            print("Sent [" + sim_type + "] -> Server Response:", reply)
        except OSError as error:
            print("Simulation step failed:", error)
        finally:
            sock.close()

    print("Demonstration complete. Check the server .log file to inspect detection telemetry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Controlled Educational Security Demonstration")
    parser.add_argument("--host", dest="host", default=DEFAULT_HOST, help="Authorized lab server IP")
    parser.add_argument("--port", dest="port", default=str(DEFAULT_PORT), help="Authorized lab server port")
    parser.add_argument("--timeout", dest="timeout", default="3.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        try:
            timeout_val = float(params.timeout)
            run_educational_demo(params.host, valid_port, timeout_val)
        except ValueError:
            print("Error: Timeout must be a number.")