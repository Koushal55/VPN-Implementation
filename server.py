# server.py (with logging)
import socket
import threading
import json
import base64
from cryptography.fernet import Fernet
import requests
import struct
import time

HOST = "0.0.0.0"
PORT = 8000
KEYFILE = "key.key"
LOGFILE = "server.log"
RECV_TIMEOUT = 10

def log(msg):
    timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
    with open(LOGFILE, "a") as f:
        f.write(f"{timestamp} {msg}\n")

def load_key():
    with open(KEYFILE, "rb") as f:
        return f.read()

def recv_all(conn, n):
    data = b""
    while len(data) < n:
        part = conn.recv(n - len(data))
        if not part:
            return None
        data += part
    return data

def handle_client(conn, addr, fernet):
    try:
        raw_len = recv_all(conn, 4)
        if not raw_len:
            return
        (msg_len,) = struct.unpack(">I", raw_len)
        ciphertext = recv_all(conn, msg_len)
        if ciphertext is None:
            return

        plaintext = fernet.decrypt(ciphertext)
        req = json.loads(plaintext.decode("utf-8"))

        url = req.get("url")
        method = req.get("method", "GET").upper()

        log(f"Client {addr} requested: {method} {url}")

        # Perform the request
        try:
            resp = requests.request(method, url, timeout=10)
            status = resp.status_code
            content = resp.content
            size = len(content)
        except Exception as e:
            status = 0
            content = f"Error: {e}".encode()
            size = len(content)
            log(f"Error fetching {url}: {e}")

        content_b64 = base64.b64encode(content).decode("utf-8")

        response_obj = {
            "status": status,
            "headers": dict(resp.headers) if status != 0 else {},
            "content_b64": content_b64,
            "server_info": {"host": HOST, "port": PORT}
        }

        resp_json = json.dumps(response_obj).encode("utf-8")
        resp_cipher = fernet.encrypt(resp_json)

        conn.sendall(struct.pack(">I", len(resp_cipher)))
        conn.sendall(resp_cipher)

        log(f"Response -> {addr}: status={status}, size={size} bytes")

    except Exception as e:
        log(f"Unknown error: {e}")
    finally:
        conn.close()

def start_server():
    key = load_key()
    fernet = Fernet(key)

    # Clear old log
    open(LOGFILE, "w").close()

    log("Server started.")

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(5)

    log(f"Listening on {HOST}:{PORT}")

    try:
        while True:
            conn, addr = s.accept()
            conn.settimeout(RECV_TIMEOUT)
            log(f"Client connected: {addr}")

            t = threading.Thread(target=handle_client, args=(conn, addr, fernet), daemon=True)
            t.start()
    except KeyboardInterrupt:
        log("Server shut down.")
    finally:
        s.close()

if __name__ == "__main__":
    start_server()
