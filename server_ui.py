import streamlit as st
import pandas as pd
import time
import re
import os

# --- Configuration ---
LOGFILE = "server.log"
st.set_page_config(page_title="VPN Server Admin", page_icon="🖥️", layout="wide")

# --- Custom CSS for Terminal Look ---
st.markdown("""
<style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
    }
    .terminal-window {
        background-color: #000000;
        color: #33ff33;
        font-family: 'Consolas', 'Monaco', monospace;
        padding: 15px;
        border-radius: 8px;
        height: 400px;
        overflow-y: scroll;
        border: 2px solid #333;
        box-shadow: 0px 0px 10px rgba(0, 255, 0, 0.2);
    }
    .log-line {
        margin: 2px 0;
        border-bottom: 1px solid #111;
        font-size: 14px;
    }
    .log-timestamp { color: #888; margin-right: 10px; }
    .log-error { color: #ff4444; font-weight: bold; }
    .log-success { color: #33ff33; }
    .metric-card {
        background-color: #1e2130;
        border: 1px solid #333;
        padding: 15px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

st.title("🖥️ MiniVPN Server Command Center")

# --- Parsing Logic ---
def parse_log_line(line):
    # Regex to extract timestamp and message
    timestamp_match = re.match(r"\[(.*?)\]\s+(.*)", line)
    if not timestamp_match:
        return None
    return timestamp_match.groups()

def get_log_data():
    if not os.path.exists(LOGFILE):
        return pd.DataFrame(), []
    
    with open(LOGFILE, "r") as f:
        raw_lines = f.readlines()
        
    parsed_data = []
    for line in raw_lines:
        match = parse_log_line(line)
        if match:
            ts, msg = match
            
            # --- IMPROVED LOGIC STARTS HERE ---
            # Convert to lowercase to catch "error", "Error", "ERROR", "failed", etc.
            msg_lower = msg.lower()
            
            status = "INFO"
            
            # 1. Check for Failures first (Broad detection)
            if any(x in msg_lower for x in ["error", "exception", "failed", "invalid", "traceback", "closed", "refused"]):
                status = "ERROR"
            
            # 2. Check for Requests
            elif "requested" in msg_lower:
                status = "REQUEST"
            
            # 3. Check for Responses
            elif "response" in msg_lower:
                status = "RESPONSE"
            
            parsed_data.append({
                "timestamp": ts,
                "message": msg,
                "status": status,
                "raw": line.strip()
            })
            
    return pd.DataFrame(parsed_data), raw_lines

# --- Main Layout ---
df, raw_lines = get_log_data()

# 1. Metrics Row
col1, col2, col3, col4 = st.columns(4)

total_reqs = len(df[df['status'] == 'REQUEST']) if not df.empty else 0
total_errs = len(df[df['status'] == 'ERROR']) if not df.empty else 0

# Calculate success rate
success_rate = 100.0
if total_reqs > 0:
    # Prevent negative percentages if logs are weird/out of sync
    safe_errors = min(total_errs, total_reqs)
    success_rate = ((total_reqs - safe_errors) / total_reqs) * 100

with col1:
    st.metric("Total Requests", total_reqs, delta=f"{len(df)} logs")
with col2:
    st.metric("Success Rate", f"{success_rate:.1f}%", delta_color="normal" if success_rate > 90 else "inverse")
with col3:
    st.metric("Active Errors", total_errs, delta_color="inverse")
with col4:
    status_text = "🟢 ONLINE" if not df.empty else "🔴 OFFLINE"
    st.metric("System Status", status_text)

# 2. Live Terminal and Charts
col_term, col_charts = st.columns([2, 1])

with col_term:
    st.subheader("📟 Live Server Logs")
    
    # Reverse lines to show newest at top
    reversed_lines = raw_lines[::-1] if raw_lines else ["Waiting for logs..."]
    
    # Build HTML for terminal
    terminal_html = '<div class="terminal-window">'
    for line in reversed_lines:
        color_class = "log-success"
        line_lower = line.lower()
        if any(x in line_lower for x in ["error", "exception", "failed", "invalid"]):
            color_class = "log-error"
        terminal_html += f'<div class="log-line {color_class}">{line}</div>'
    terminal_html += '</div>'
    
    st.markdown(terminal_html, unsafe_allow_html=True)
    
    # Manual Refresh Button
    if st.button("Refresh Logs 🔄"):
        st.rerun()

with col_charts:
    st.subheader("📈 Traffic Analysis")
    
    if not df.empty:
        # Status Distribution
        status_counts = df['status'].value_counts()
        st.bar_chart(status_counts, color="#00ff00")
        
        # Time Series (Requests per minute - simplified)
        if 'timestamp' in df.columns:
            try:
                # Extract hour:minute for simple grouping
                df['time_min'] = df['timestamp'].astype(str).str[:16] 
                time_counts = df.groupby('time_min').size().tail(10)
                st.line_chart(time_counts)
            except:
                st.write("Not enough data for time series.")
    else:
        st.info("No traffic data available yet.")

# Auto-refresh mechanism
time.sleep(2)
st.rerun()