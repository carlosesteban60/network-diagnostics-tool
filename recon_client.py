import argparse
import socket
import subprocess
from protocol import check_port


def dns_enumeration(domain):
    print("\n=== 1. DNS Enumeration for:", domain, "===")
    try:
        hostname, aliases, ip_list = socket.gethostbyname_ex(domain)
        print("Canonical Name:", hostname)
        print("Aliases:", aliases)
        print("IPv4 Addresses:", ip_list)
    except socket.gaierror as error:
        print("Primary DNS lookup failed:", error)

    # Check common subdomains using a list (Ch1 style)
    subdomains = ["www", "mail", "ftp", "ns1", "api"]
    print("Checking common subdomains:")
    for sub in subdomains:
        fqdn = sub + "." + domain
        try:
            sub_ip = socket.gethostbyname(fqdn)
            print("  [FOUND]", fqdn, "->", sub_ip)
        except socket.gaierror:
            pass

    # Query MX records using nslookup via subprocess (Ch2 style)
    try:
        proc = subprocess.Popen(
            ["nslookup", "-type=MX", domain],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        out_data, _ = proc.communicate()
        lines = out_data.decode("utf-8", errors="ignore").splitlines()
        print("Mail Exchanger (MX) Lookup:")
        for line in lines:
            if "mail exchanger" in line.lower() or "mx preference" in line.lower():
                print(" ", line.strip())
    except OSError as error:
        print("nslookup unavailable:", error)


def banner_grab(host, port, timeout):
    print("\n=== 2. Banner Grabbing on", host + ":" + str(port), "===")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)

    try:
        sock.connect((host, port))
        # Send HTTP HEAD probe in case service waits for client input
        sock.sendall(b"HEAD / HTTP/1.0\r\n\r\n")
        banner_bytes = sock.recv(1024)
        banner_text = banner_bytes.decode("utf-8", errors="ignore").strip()
        if banner_text:
            first_lines = banner_text.splitlines()[:4]
            for line in first_lines:
                print("  Banner:", line)
        else:
            print("  Connected, but no banner returned.")
    except socket.timeout:
        print("  Banner grab timed out.")
    except ConnectionRefusedError:
        print("  Connection refused (port closed).")
    except OSError as error:
        print("  Banner grab error:", error)
    finally:
        sock.close()


def query_whois_server(server, query, timeout):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    chunks = []
    try:
        sock.connect((server, 43))
        sock.sendall((query + "\r\n").encode("utf-8"))
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    finally:
        sock.close()
    return b"".join(chunks).decode("utf-8", errors="ignore")


def whois_lookup(domain, timeout):
    print("\n=== 3. WHOIS Lookup for:", domain, "===")
    if domain in ["localhost", "127.0.0.1"]:
        print("  Local Lab Target: Loopback interface (127.0.0.1) - Authorized Lab Environment.")
        return

    try:
        iana_reply = query_whois_server("whois.iana.org", domain, timeout)
        refer_server = ""
        for line in iana_reply.splitlines():
            if line.lower().startswith("refer:"):
                refer_server = line.split(":", 1)[1].strip()
                break

        if refer_server != "":
            print("  Referred WHOIS server:", refer_server)
            full_reply = query_whois_server(refer_server, domain, timeout)
        else:
            full_reply = iana_reply

        shown = 0
        for line in full_reply.splitlines():
            clean = line.strip()
            if clean and not clean.startswith("%") and not clean.startswith("#"):
                print(" ", clean)
                shown = shown + 1
                if shown >= 12:
                    break
    except OSError as error:
        print("  WHOIS lookup error:", error)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated Reconnaissance Module")
    parser.add_argument("--domain", dest="domain", default="localhost", help="Target domain for DNS/WHOIS")
    parser.add_argument("--host", dest="host", default="127.0.0.1", help="Target host IP for banner grabbing")
    parser.add_argument("--port", dest="port", default="8080", help="Target port for banner grabbing")
    parser.add_argument("--timeout", dest="timeout", default="4.0", help="Socket timeout in seconds")
    params = parser.parse_args()

    valid_port = check_port(params.port)
    if valid_port is not None:
        try:
            timeout_val = float(params.timeout)
            dns_enumeration(params.domain)
            banner_grab(params.host, valid_port, timeout_val)
            whois_lookup(params.domain, timeout_val)
        except ValueError:
            print("Error: Timeout must be a number.")