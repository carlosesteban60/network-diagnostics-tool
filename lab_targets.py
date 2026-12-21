import os
import socket
import subprocess
import threading
import time

LAB_HOST = "127.0.0.1"
BANNER_PORT = 8080
FTP_PORT = 2121
CMD_PORT = 2222

VALID_USER = "labuser"
VALID_PASS = "labpass123"
ALLOWED_COMMANDS = ["whoami", "hostname", "pwd", "date"]
FTP_STORAGE = "lab_ftp_files"


def handle_banner_client(conn):
    try:
        conn.settimeout(0.5)
        try:
            conn.recv(1024)
        except socket.timeout:
            pass
        conn.sendall(b"HTTP/1.1 200 OK\r\nServer: LabApache/2.4.54 (Authorized-Lab)\r\n\r\n")
    except OSError:
        pass
    finally:
        conn.close()


def start_banner_service():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LAB_HOST, BANNER_PORT))
    srv.listen(5)
    print("[Lab Banner Service] Listening on", LAB_HOST + ":" + str(BANNER_PORT))
    while True:
        conn, _ = srv.accept()
        t = threading.Thread(target=handle_banner_client, args=(conn,))
        t.start()


def handle_ftp_client(conn):
    if not os.path.exists(FTP_STORAGE):
        os.makedirs(FTP_STORAGE)

    conn.sendall(b"220 Authorized Lab FTP Server Ready\r\n")
    authed = False
    username = ""
    pasv_sock = None

    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break
            line = data.decode("utf-8", errors="ignore").strip()
            parts = line.split(" ", 1)
            cmd = parts[0].upper()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "USER":
                username = arg
                conn.sendall(b"331 Password required\r\n")
            elif cmd == "PASS":
                if username == VALID_USER and arg == VALID_PASS:
                    authed = True
                    conn.sendall(b"230 Login successful\r\n")
                else:
                    conn.sendall(b"530 Login incorrect\r\n")
            elif cmd == "SYST":
                conn.sendall(b"215 UNIX Type: L8\r\n")
            elif cmd == "TYPE":
                conn.sendall(b"200 Type set\r\n")
            elif cmd == "PWD":
                conn.sendall(b'257 "/" is current directory\r\n')
            elif cmd == "PASV":
                if pasv_sock is not None:
                    pasv_sock.close()
                pasv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                pasv_sock.bind((LAB_HOST, 0))
                pasv_sock.listen(1)
                port = pasv_sock.getsockname()[1]
                p1 = port // 256
                p2 = port % 256
                msg = "227 Entering Passive Mode (127,0,0,1," + str(p1) + "," + str(p2) + ")\r\n"
                conn.sendall(msg.encode("utf-8"))
            elif cmd == "STOR" and authed and pasv_sock is not None:
                conn.sendall(b"150 Opening binary data connection\r\n")
                dconn, _ = pasv_sock.accept()
                save_path = os.path.join(FTP_STORAGE, os.path.basename(arg))
                with open(save_path, "wb") as file:
                    while True:
                        chunk = dconn.recv(4096)
                        if not chunk:
                            break
                        file.write(chunk)
                dconn.close()
                pasv_sock.close()
                pasv_sock = None
                conn.sendall(b"226 Transfer complete\r\n")
            elif cmd == "RETR" and authed and pasv_sock is not None:
                read_path = os.path.join(FTP_STORAGE, os.path.basename(arg))
                if os.path.isfile(read_path):
                    conn.sendall(b"150 Opening binary data connection\r\n")
                    dconn, _ = pasv_sock.accept()
                    with open(read_path, "rb") as file:
                        dconn.sendall(file.read())
                    dconn.close()
                    pasv_sock.close()
                    pasv_sock = None
                    conn.sendall(b"226 Transfer complete\r\n")
                else:
                    conn.sendall(b"550 File not found\r\n")
            elif cmd == "QUIT":
                conn.sendall(b"221 Goodbye\r\n")
                break
            else:
                conn.sendall(b"500 Command not supported\r\n")
    except OSError:
        pass
    finally:
        if pasv_sock is not None:
            pasv_sock.close()
        conn.close()


def start_ftp_service():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LAB_HOST, FTP_PORT))
    srv.listen(5)
    print("[Lab FTP Service] Listening on", LAB_HOST + ":" + str(FTP_PORT))
    while True:
        conn, _ = srv.accept()
        t = threading.Thread(target=handle_ftp_client, args=(conn,))
        t.start()


def handle_cmd_client(conn):
    conn.sendall(b"SSH-2.0-LabAuthShell_1.0\n")
    authed = False
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break
            line = data.decode("utf-8", errors="ignore").strip()
            parts = line.split("|")
            action = parts[0].upper()

            if action == "AUTH" and len(parts) == 3:
                if parts[1] == VALID_USER and parts[2] == VALID_PASS:
                    authed = True
                    conn.sendall(b"AUTH_OK\n")
                else:
                    conn.sendall(b"AUTH_FAIL\n")
            elif action == "EXEC" and len(parts) == 2:
                if not authed:
                    conn.sendall(b"ERROR|Not authenticated\n")
                else:
                    cmd = parts[1].strip()
                    if cmd not in ALLOWED_COMMANDS:
                        conn.sendall(b"ERROR|Command not in authorized harmless allowlist\n")
                    else:
                        if cmd == "pwd":
                            output = os.getcwd()
                        elif cmd == "date":
                            output = time.ctime()
                        else:
                            proc = subprocess.Popen([cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                            out_bytes, err_bytes = proc.communicate()
                            output = out_bytes.decode("utf-8", errors="ignore").strip()
                            if not output:
                                output = err_bytes.decode("utf-8", errors="ignore").strip()
                        conn.sendall(("OUTPUT|" + output + "\n").encode("utf-8"))
            elif action == "QUIT":
                conn.sendall(b"BYE\n")
                break
            else:
                conn.sendall(b"ERROR|Unsupported request\n")
    except OSError:
        pass
    finally:
        conn.close()


def start_cmd_service():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LAB_HOST, CMD_PORT))
    srv.listen(5)
    print("[Lab Authorized Command Service] Listening on", LAB_HOST + ":" + str(CMD_PORT))
    while True:
        conn, _ = srv.accept()
        t = threading.Thread(target=handle_cmd_client, args=(conn,))
        t.start()


if __name__ == "__main__":
    print("Starting Authorized Lab Target Services (Press Ctrl+C to stop)...")
    t1 = threading.Thread(target=start_banner_service)
    t2 = threading.Thread(target=start_ftp_service)
    t3 = threading.Thread(target=start_cmd_service)
    t1.start()
    t2.start()
    t3.start()
    t1.join()