# Multithreaded Network Diagnostics & Security Automation Suite (Phase 1 & Phase 2)

A Python-based client-server network diagnostics and authorized security automation toolkit built using standard library networking, multithreading, and system modules (`socket`, `threading`, `argparse`, `os`, `sys`, `subprocess`, `ftplib`, and `time`).

---

| Student Name | Student ID | Assigned Modules | Phase 2 Role |
| :--- | :--- | :--- | :--- |
| Yassin Qteishat | 202311401 | `server.py`, `protocol.py`, `edu_demo_client.py` | Server Refactor, Audit Logging & Controlled Security Demo |
| Mohammad Shiary | 202310033 | `recon_client.py` | DNS Enumeration, Banner Grabbing & WHOIS Reconnaissance |
| Haitham Alsaadi | 202220093 | `ftp_ssh_client.py` | FTP Authentication/File Transfer & Authorized Remote Commands |
| Husam Allouzi | 202020110 | `lab_targets.py`, Docs | Local Authorized Lab Targets & Repository Documentation |

---

## Ethical & Authorized Scope Notice

All reconnaissance, file transfer, remote command execution, and payload simulation modules in this project are designed strictly for **educational use within an authorized local laboratory environment (`127.0.0.1` / `localhost`)**. Unauthorized scanning, credential testing, or exploitation against external systems is strictly prohibited.

---

## Project Architecture

### Phase 1: Core Network Diagnostics (Refactored)
* **`protocol.py`**: Shared network configuration constants (`DEFAULT_HOST`, `DEFAULT_PORT`), port validation (`check_port`), and newline-delimited TCP message helpers (`send_line`, `recv_line`).
* **`server.py`**: Multithreaded TCP server (`threading.Thread` + `threading.Lock`) handling `PING`, `ECHO`, `STATS`, and safe educational simulation (`SIM_PAYLOAD`) requests while logging timestamped events to `diagnostics_server_YYYYMMDD_HHMMSS.log`.
* **`ping_client.py`**: TCP reachability client measuring connection establishment and `PING` / `PONG|OK` response latency.
* **`echo_client.py`**: Multi-probe latency client sending sequential `ECHO` packets and computing Minimum, Average, and Maximum Round-Trip Time (RTT) alongside timeout and error counts.
* **`stats_client.py`**: Monitoring client querying server uptime (in seconds) and total completed requests.

### Phase 2: Authorized Security Automation Modules
* **`lab_targets.py`**: Local authorized test suite running three isolated loopback services on `127.0.0.1`:
  * **Port `8080`**: HTTP service banner responder for banner grabbing tests.
  * **Port `2121`**: Local FTP lab server (`labuser` / `labpass123`) supporting passive-mode `STOR` uploads and `RETR` downloads.
  * **Port `2222`**: Authenticated command service (`labuser` / `labpass123`) restricted strictly to an allowlist of harmless commands (`whoami`, `hostname`, `pwd`, `date`).
* **`recon_client.py`**: Automated reconnaissance module performing DNS enumeration (`socket.gethostbyname_ex` + `nslookup`), TCP service banner grabbing, and TCP port 43 WHOIS queries.
* **`ftp_ssh_client.py`**: Authenticated FTP file transfer client (`ftplib`) and authorized remote command client (`socket`).
* **`edu_demo_client.py`**: Controlled educational security demonstration restricted to `127.0.0.1` / `localhost`, sending simulated telemetry (`HELLO_LAB`, `CHECK_ENV`) to `server.py` for log inspection.

---

## How to Run & Test Locally (3 Terminals)

1. **Terminal 1 — Start the Diagnostics Server:**
   ```bash
   python server.py --host 127.0.0.1 --port 5050
   ```

2. **Terminal 2 — Start the Local Authorized Lab Targets:**
   ```bash
   python lab_targets.py
   ```

3. **Terminal 3 — Execute Phase 1 & Phase 2 Clients:**
   ```bash
   # Phase 1 Diagnostics
   python ping_client.py --host 127.0.0.1 --port 5050
   python echo_client.py --host 127.0.0.1 --port 5050 --count 5 --msg Test123
   python stats_client.py --host 127.0.0.1 --port 5050

   # Phase 2 Automation Modules
   python recon_client.py --domain localhost --host 127.0.0.1 --port 8080
   python ftp_ssh_client.py --host 127.0.0.1 --ftp-port 2121 --cmd-port 2222
   python edu_demo_client.py --host 127.0.0.1 --port 5050
   ```
