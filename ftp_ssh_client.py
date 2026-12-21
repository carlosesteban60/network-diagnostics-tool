import argparse
import ftplib
import os
import socket
from protocol import check_port, send_line, recv_line


def run_ftp_interaction(host, port, username, password, local_file, timeout):
    print("\n=== 1. FTP Login & File Transfer on", host + ":" + str(port), "===")

    # Create a sample file to upload if it does not exist yet
    if not os.path.exists(local_file):
        with open(local_file, "w", encoding="utf-8") as file:
            file.write("Phase 2 Authorized Lab FTP Verification File\n")

    ftp = ftplib.FTP()
    try:
        banner = ftp.connect(host, port, timeout=timeout)
        print("Connected ->", banner)

        login_msg = ftp.login(username, password)
        print("Authentication ->", login_msg)

        remote_name = os.path.basename(local_file)
        with open(local_file, "rb") as upload_file:
            stor_msg = ftp.storbinary("STOR " + remote_name, upload_file)
            print("Upload (" + remote_name + ") ->", stor_msg)

        downloaded_name = "downloaded_" + remote_name
        with open(downloaded_name, "wb") as download_file:
            retr_msg = ftp.retrbinary("RETR " + remote_name, download_file.write)
            print("Download (" + downloaded_name + ") ->", retr_msg)

        ftp.quit()
    except ftplib.all_errors as error:
        print("FTP interaction failed:", error)


def run_authorized_remote_commands(host, port, username, password, timeout):
    print("\n=== 2. Authorized Remote Command Execution on", host + ":" + str(port), "===")
    harmless_commands = ["whoami", "hostname", "pwd", "date"]

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)

    try:
        sock.connect((host, port))
        banner = recv_line(sock)
        print("Connected ->", banner)

        send_line(sock, "AUTH|" + username + "|" + password)
        auth_reply = recv_line(sock)
        if auth_reply != "AUTH_OK":
            print("Authentication failed ->", auth_reply)
            return

        print("Authentication -> Verified successfully")

        for cmd in harmless_commands:
            send_line(sock, "EXEC|" + cmd)
            result = recv_line(sock)
            print("  Command [" + cmd + "] ->", result)

        send_line(sock, "QUIT")
        recv_line(sock)
    except OSError as error:
        print("Remote command session error:", error)
    finally:
        sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FTP and Authorized Remote Command Module")
    parser.add_argument("--host", dest="host", default="127.0.0.1", help="Authorized lab server IP")
    parser.add_argument("--ftp-port", dest="ftp_port", default="2121", help="FTP service port")
    parser.add_argument("--cmd-port", dest="cmd_port", default="2222", help="Authorized command port")
    parser.add_argument("--user", dest="user", default="labuser", help="Authorized username")
    parser.add_argument("--password", dest="password", default="labpass123", help="Authorized password")
    parser.add_argument("--file", dest="file", default="lab_upload.txt", help="Sample file to transfer")
    parser.add_argument("--timeout", dest="timeout", default="4.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_ftp = check_port(params.ftp_port)
    valid_cmd = check_port(params.cmd_port)

    if valid_ftp is not None and valid_cmd is not None:
        try:
            timeout_val = float(params.timeout)
            run_ftp_interaction(params.host, valid_ftp, params.user, params.password, params.file, timeout_val)
            run_authorized_remote_commands(params.host, valid_cmd, params.user, params.password, timeout_val)
        except ValueError:
            print("Error: Timeout must be a number.")