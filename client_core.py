# client_core.py
import socket
import json
import base64
import struct
from cryptography.fernet import Fernet
from typing import Optional

KEYFILE = "key.key"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
RECV_TIMEOUT = 15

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

class MiniVPNClient:
    def __init__(self, key: bytes, host=DEFAULT_HOST, port=DEFAULT_PORT):
        self.fernet = Fernet(key)
        self.host = host
        self.port = port

    def send_request(self, url: str, method: str = "GET", timeout: int = 10) -> Optional[dict]:
        payload = {"url": url, "method": method}
        raw = json.dumps(payload).encode("utf-8")
        cipher = self.fernet.encrypt(raw)
        try:
            with socket.create_connection((self.host, self.port), timeout=timeout) as s:
                s.sendall(struct.pack(">I", len(cipher)))
                s.sendall(cipher)

                # read response length
                raw_len = recv_all(s, 4)
                if not raw_len:
                    raise RuntimeError("No response length")
                (msg_len,) = struct.unpack(">I", raw_len)
                resp_cipher = recv_all(s, msg_len)
                if resp_cipher is None:
                    raise RuntimeError("Incomplete response")

                resp_plain = self.fernet.decrypt(resp_cipher)
                resp_obj = json.loads(resp_plain.decode("utf-8"))
                # decode content
                resp_obj["content_bytes"] = base64.b64decode(resp_obj.get("content_b64", ""))
                return resp_obj
        except Exception as e:
            return {"error": str(e)}

if __name__ == "__main__":
    key = load_key()
    c = MiniVPNClient(key)
    r = c.send_request("https://httpbin.org/get")
    print(r.get("status"), r.get("headers"))
    print("Preview:", r.get("content_bytes")[:500])
