# client_ui.py
import streamlit as st
import time
from client_core import MiniVPNClient, load_key

st.set_page_config(page_title="MiniVPN (Encrypted Tunnel)", layout="centered")

st.title("MiniVPN — Encrypted Tunnel Demo")
st.markdown("Simple client → encrypt → server → fetch → encrypt → client demo (Fernet)")

col1, col2 = st.columns([2,1])

with col1:
    url = st.text_input("URL to fetch (include https://)", "https://httpbin.org/get")
    method = st.selectbox("Method", ["GET", "HEAD"])
    server_host = st.text_input("Server Host", "127.0.0.1")
    server_port = st.number_input("Server Port", min_value=1, max_value=65535, value=8000)
    if st.button("Send through encrypted tunnel"):
        key = load_key()
        client = MiniVPNClient(key, host=server_host, port=server_port)
        start = time.time()
        with st.spinner("Contacting server..."):
            resp = client.send_request(url, method=method, timeout=15)
        elapsed = time.time() - start

        if resp is None:
            st.error("No response (timeout or connection error).")
        elif resp.get("error"):
            st.error(f"Error: {resp['error']}")
        else:
            st.success(f"Received (status {resp.get('status')}) in {elapsed:.2f}s")
            server_info = resp.get("server_info")
            st.write("Server socket info:", server_info)
            st.write("Response headers:", resp.get("headers"))

            content_bytes = resp.get("content_bytes", b"")
            try:
                content_text = content_bytes.decode("utf-8")
            except Exception:
                content_text = None

            if content_text is not None:
                st.subheader("Content preview (first 4000 chars)")
                st.code(content_text[:4000], language="html")
            else:
                st.subheader("Binary content (base64):")
                import base64
                st.code(base64.b64encode(content_bytes)[:4000])

with col2:
    st.subheader("Encryption & Tunnel")
    st.write("Client encrypts the request with a Fernet key and sends ciphertext to server.")
    st.write("Server decrypts, performs the request, encrypts the response, and sends it back.")
    st.markdown("""
**Notes**
- Keep `key.key` in the same folder as the scripts.
- Do not commit `key.key` to public GitHub (use .gitignore).
- The UI shows a preview. For large pages, only a snippet is shown.
""")
