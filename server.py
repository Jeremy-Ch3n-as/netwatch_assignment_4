"""NetWatch server.
- UDP 9999: receives metrics (CPU, memory) from agents
- TCP 9998: agent registration and alerts
- HTTP 8080: web dashboard
"""
import json
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UDP_PORT = 9999
TCP_PORT = 9998
HTTP_PORT = 8080
HISTORY = 60   # number of points kept for the charts

lock = threading.Lock()
agents = {}    # agent name -> its statistics


def new_agent(name):
    return {"name": name, "online": True, "received": 0, "lost": 0, "last_seq": -1,
            "cpu": 0, "mem": 0, "cpu_history": [], "mem_history": [], "alerts": []}


def udp_listener():
    """Receive metrics. UDP never reports lost packets, so we detect them with the
    sequence number: receiving seq 3 then seq 6 means packets 4 and 5 were lost."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", UDP_PORT))
    while True:
        data, _ = sock.recvfrom(1024)
        msg = json.loads(data.decode())
        with lock:
            a = agents.setdefault(msg["agent"], new_agent(msg["agent"]))
            if a["last_seq"] != -1 and msg["seq"] > a["last_seq"] + 1:
                a["lost"] += msg["seq"] - a["last_seq"] - 1
            a["last_seq"] = max(a["last_seq"], msg["seq"])
            a["received"] += 1
            a["cpu"], a["mem"] = msg["cpu"], msg["mem"]
            a["cpu_history"] = (a["cpu_history"] + [msg["cpu"]])[-HISTORY:]
            a["mem_history"] = (a["mem_history"] + [msg["mem"]])[-HISTORY:]


def handle_tcp_client(conn):
    """One thread per agent: handles its registration and its alerts."""
    name = None
    for line in conn.makefile("r"):            # one JSON message per line
        msg = json.loads(line)
        with lock:
            if msg["type"] == "register":
                name = msg["agent"]
                agents[name] = new_agent(name)  # new session: counters start at zero
                conn.sendall(b"registered\n")
            elif msg["type"] == "alert" and name:
                text = time.strftime("%H:%M:%S ") + msg["text"]
                agents[name]["alerts"] = (agents[name]["alerts"] + [text])[-5:]
    with lock:                                  # connection closed: agent is offline
        if name in agents:
            agents[name]["online"] = False
    conn.close()


def tcp_listener():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", TCP_PORT))
    sock.listen()
    while True:
        conn, _ = sock.accept()
        threading.Thread(target=handle_tcp_client, args=(conn,), daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/state":           # the page asks for this every second
            with lock:
                body, kind = json.dumps(list(agents.values())).encode(), "application/json"
        else:                                   # anything else: send the dashboard page
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html")
            with open(path, "rb") as f:
                body, kind = f.read(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):               # keep the terminal quiet
        pass


if __name__ == "__main__":
    threading.Thread(target=udp_listener, daemon=True).start()
    threading.Thread(target=tcp_listener, daemon=True).start()
    print(f"NetWatch running. Open http://localhost:{HTTP_PORT} in your browser (Ctrl+C to stop).")
    ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), Handler).serve_forever()
