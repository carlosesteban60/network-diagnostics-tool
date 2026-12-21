import argparse
import socket
import time
from protocol import DEFAULT_HOST, DEFAULT_PORT, check_port, send_line, recv_line


def run_echo(host, port, count, message, timeout):
    rtt_list = []
    timeouts = 0
    errors = 0

    print("Sending", count, "ECHO probes to", host + ":" + str(port))

    for seq in range(1, count + 1):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)

        try:
            sock.connect((host, port))
            start = time.time()
            send_line(sock, "ECHO|" + str(seq) + "|" + message)
            reply = recv_line(sock)
            rtt_ms = (time.time() - start) * 1000

            parts = reply.split("|")
            if len(parts) == 3 and parts[0] == "ECHO_REPLY" and parts[1] == str(seq):
                rtt_list.append(rtt_ms)
                print("Probe", seq, ": Reply from", host, "seq=" + parts[1], "RTT=" + str(round(rtt_ms, 2)) + " ms")
            else:
                errors = errors + 1
                print("Probe", seq, ": Unexpected reply ->", reply)

        except socket.timeout:
            timeouts = timeouts + 1
            print("Probe", seq, ": Request timed out.")
        except OSError as error:
            errors = errors + 1
            print("Probe", seq, ": Connection error ->", error)
        finally:
            sock.close()

    print("\n--- ECHO Summary ---")
    print("Sent:", count, "| Received:", len(rtt_list), "| Timeouts:", timeouts, "| Errors:", errors)
    if len(rtt_list) > 0:
        min_rtt = round(min(rtt_list), 2)
        max_rtt = round(max(rtt_list), 2)
        avg_rtt = round(sum(rtt_list) / len(rtt_list), 2)
        print("Min RTT:", min_rtt, "ms | Avg RTT:", avg_rtt, "ms | Max RTT:", max_rtt, "ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TCP Echo Latency Probe Client")
    parser.add_argument("--host", dest="host", default=DEFAULT_HOST, help="Target server IP")
    parser.add_argument("--port", dest="port", default=str(DEFAULT_PORT), help="Target server port")
    parser.add_argument("--count", dest="count", default="5", help="Number of echo probes")
    parser.add_argument("--msg", dest="msg", default="HelloNet", help="Payload string")
    parser.add_argument("--timeout", dest="timeout", default="3.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        try:
            probe_count = int(params.count)
            timeout_val = float(params.timeout)
            run_echo(params.host, valid_port, probe_count, params.msg, timeout_val)
        except ValueError:
            print("Error: Count must be an integer and timeout must be a number.")