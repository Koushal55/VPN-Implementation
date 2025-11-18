# server_ui.py
import streamlit as st
import pandas as pd
import time
import re
import os

LOGFILE = "server.log"

st.set_page_config(page_title="MiniVPN Server Dashboard", layout="wide")
st.title("🖥️ MiniVPN Server Dashboard")
st.markdown("Live monitoring of encrypted tunnel requests.")

# ---------- Utility ----------
def parse_log_line(line):
    # Example line: [2025-01-05 18:23:00] Client ('127.0.0.1', 52000) requested: GET https://google.com
    timestamp_match = re.match(r"\[(.*?)\]\s+(.*)", line)
    if not timestamp_match:
        return None
    ts, msg = timestamp_match.groups()
    return ts, msg

# ---------- Read logs ----------
def load_logs():
    if not os.path.exists(LOGFILE):
        return pd.DataFrame(columns=["timestamp", "event", "url", "status", "size"])

    rows = []
    with open(LOGFILE, "r") as f:
        lines = f.readlines()

    for line in lines:
        parsed = parse_log_line(line)
        if not parsed:
            continue
        ts, msg = parsed
        url = ""
        status = ""
        size = ""

        if "requested:" in msg:
            try:
                parts = msg.split()
                method = parts[-2]
                url = parts[-1]
                event = f"Request: {method}"
            except:
                event = "Request"
        elif "Response" in msg:
            # Response -> ('127.0.0.1', 62000): status=200, size=15423 bytes
            match_status = re.search(r"status=(\d+)", msg)
            match_size = re.search(r"size=(\d+)", msg)
            status = match_status.group(1) if match_status else ""
            size = match_size.group(1) if match_size else ""
            event = "Response"
        else:
            event = msg

        rows.append([ts, event, url, status, size])

    df = pd.DataFrame(rows, columns=["timestamp", "event", "url", "status", "size"])
    return df

# ---------- Refresh Loop ----------
refresh_rate = st.sidebar.slider("Refresh every (seconds)", 1, 10, 2)

placeholder = st.empty()

while True:
    df = load_logs()

    with placeholder.container():
        st.subheader("📊 Recent Activity")
        st.dataframe(df.tail(20), height=400)

        col1, col2 = st.columns(2)

        with col1:
            st.write("### Requests per Status Code")
            if not df.empty:
                status_count = df[df["event"] == "Response"].groupby("status").size()
                st.bar_chart(status_count)

        with col2:
            st.write("### Top Requested Domains")
            if not df.empty:
                df_urls = df[df["url"] != ""]
                if not df_urls.empty:
                    df_urls["domain"] = df_urls["url"].apply(lambda u: u.split("/")[2] if "://" in u else u)
                    domain_count = df_urls["domain"].value_counts().head(10)
                    st.bar_chart(domain_count)

        st.write("### Raw Log Output")
        st.code(open(LOGFILE).read(), language="text")

    time.sleep(refresh_rate)
