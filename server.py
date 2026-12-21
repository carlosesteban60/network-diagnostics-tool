import argparse
import os
import socket
import sys
import threading
import time
from protocol import DEFAULT_HOST, DEFAULT_PORT, check_port, send_line, recv_line

lock = threading.Lock()
completed_requests = 0
start_time = time.time()
log_filename = ""


def write_log(text):
    timestamp = time.ctime()
    line = "[" + timestamp + "] " + text + "\n"
    lock.acquire()
    try:
        with open(log_filename, "a", encoding="utf-8") as file:
            file.write(line)
    finally:
        lock.release()


def increment_requests():
    global completed_requests
    lock.acquire()
    try:
        completed_requests = completed_requests + 1
    finally:
        lock.release()


def get_stats():
    uptime = round(time.time() - start_time, 2)
    lock.acquire()
    try:
        count = completed_requests
    finally:
        lock.release()
    return uptime, count


def handle_client(conn, addr):
    client_label = addr[0] + ":" + str(addr[1])
    write_log("CONNECTED client=" + client_label)

    try:
        while True:
            request = recv_line(conn)
            if not request:
                break

            parts = request.split("|")
            command = parts[0].upper()

            if command == "PING":
                increment_requests()
                write_log("REQUEST client=" + client_label + " cmd=PING status=OK")
                send_line(conn, "PONG|OK")

            elif command == "ECHO":
                if len(parts) < 3:
                    write_log("REQUEST client=" + client_label + " cmd=ECHO status=INVALID")
                    send_line(conn, "ERROR|Invalid ECHO format")
                else:
                    seq_id = parts[1]
                    payload = parts[2]
                    increment_requests()
                    write_log("REQUEST client=" + client_label + " cmd=ECHO seq=" + seq_id + " status=OK")
                    send_line(conn, "ECHO_REPLY|" + seq_id + "|" + payload)

            elif command == "STATS":
                increment_requests()
                uptime, count = get_stats()
                write_log("REQUEST client=" + client_label + " cmd=STATS status=OK")
                send_line(conn, "STATS_REPLY|" + str(uptime) + "|" + str(count))

            elif command == "SIM_PAYLOAD":
                # Safe educational payload demonstration (no command execution)
                if len(parts) < 3:
                    write_log("SECURITY_DEMO client=" + client_label + " status=INVALID")
                    send_line(conn, "SIM_ERROR|Invalid simulation format")
                else:
                    sim_type = parts[1]
                    sim_note = parts[2]
                    increment_requests()
                    write_log(
                        "SECURITY_DEMO client=" + client_label
                        + " type=" + sim_type + " note=" + sim_note + " action=LOGGED_SAFELY"
                    )
                    if sim_type == "CHECK_ENV":
                        info = "os=" + os.name + ",platform=" + sys.platform
                        send_line(conn, "SIM_ACK|ENV_REPORT|" + info)
                    else:
                        send_line(conn, "SIM_ACK|BEACON_LOGGED|" + sim_note)

            else:
                write_log("REQUEST client=" + client_label + " cmd=" + command + " status=UNKNOWN")
                send_line(conn, "ERROR|Unknown command")

    except socket.timeout:
        write_log("TIMEOUT client=" + client_label)
    except Exception as error:
        write_log("ERROR client=" + client_label + " detail=" + str(error))
    finally:
        conn.close()
        write_log("DISCONNECTED client=" + client_label)


def start_server(host, port):
    global log_filename, start_time
    start_time = time.time()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    log_filename = "diagnostics_server_" + stamp + ".log"

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_sock.bind((host, port))
        server_sock.listen(5)
    except OSError as error:
        print("Failed to start server:", error)
        server_sock.close()
        return

    print("Diagnostics Server listening on", host, "port", port)
    print("Logging events to:", log_filename)
    write_log("SERVER_STARTED host=" + host + " port=" + str(port))

    try:
        while True:
            conn, addr = server_sock.accept()
            conn.settimeout(15.0)
            t = threading.Thread(target=handle_client, args=(conn, addr))
            t.start()
    except KeyboardInterrupt:
        print("\nServer shutting down...")
        write_log("SERVER_STOPPED")
    finally:
        server_sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multithreaded Network Diagnostics Server")
    parser.add_argument("--host", dest="host", default=DEFAULT_HOST, help="Server bind IP")
    parser.add_argument("--port", dest="port", default=str(DEFAULT_PORT), help="Server bind port")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        start_server(params.host, valid_port)