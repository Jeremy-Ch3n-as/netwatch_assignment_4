# NetWatch - Real-Time Network Monitoring Dashboard (TCP + UDP)

NetWatch monitors computers over a network. An **agent** running on each machine sends its real CPU and memory usage to a **server**, which shows everything in a live web dashboard: charts, packets received, packets lost, packet loss percentage, connection status and alerts.

Python 3 with one small library (`psutil`) for reading the CPU and memory.

## Problem it solves
Network and system administrators need to see the state of several machines in real time, know if the connection to a machine is degrading (packet loss), and be sure to receive alerts when something goes wrong.

## How TCP and UDP are used

| Data | Protocol | Port | Why |
|---|---|---|---|
| CPU and memory metrics (every second) | UDP | 9999 | Fast and lightweight. Losing one measurement is not a problem, a new one arrives a second later. |
| Registration and alerts (high CPU) | TCP | 9998 | An alert must never be lost. TCP guarantees delivery and order, and tells us when an agent disconnects. |
| Dashboard | HTTP (runs on TCP) | 8080 | The browser asks the server for the data every second. |

```
agent ---- UDP 9999: metrics + sequence number ----> server ---- HTTP 8080 ----> browser dashboard
agent <--- TCP 9998: register / reply / alerts ----> server
```

### How the protocols work in the code
- **TCP** (`SOCK_STREAM`): the agent connects to the server (three-way handshake), registers and receives a reply. The connection stays open and alerts go through it. If the agent stops, the connection closes and the dashboard shows it as offline. TCP is a stream of bytes with no message boundaries, so each message is one JSON object on its own line.
- **UDP** (`SOCK_DGRAM`): no connection. The agent sends each measurement and does not wait for an answer. UDP never says when a packet is lost, so every measurement carries a **sequence number**: if the server receives number 3 then number 6, it knows packets 4 and 5 were lost.
- **Simulated bad network**: on one machine, almost no packet is lost, so `agent.py` has a `--loss` option that drops a chosen share of UDP packets on purpose. TCP is not affected, which shows the difference between the two protocols.

## Files
- `server.py` - UDP listener, TCP listener and web server (three threads).
- `agent.py` - reads CPU and memory with `psutil`, sends metrics (UDP) and alerts (TCP).
- `dashboard.html` - the web page (plain HTML, CSS and JavaScript, no external library).
- `run_demo.py` - starts the server and three agents (0 %, 30 % and 60 % packet loss) and opens the dashboard.
- `requirements.txt` - the only dependency: `psutil`.

## How to run
Install the dependency once:
```
pip install psutil
```
Quick demo (one command, opens the browser):
```
python run_demo.py
```
Or manually, one terminal each, then open http://localhost:8080 :
```
python server.py
python agent.py my-pc
python agent.py my-pc-lossy --loss 0.3
```
To monitor other computers, run `server.py` on one machine and start `python agent.py NAME --server SERVER_IP` on each of the others. Stop with Ctrl+C.

Options of `agent.py`: `--server` (server address), `--loss` (share of UDP packets dropped, 0 to 1), `--alert-cpu` (CPU % that triggers a TCP alert, default 80).

Note: in the demo, the three agents run on the same computer, so they report the same CPU and memory. What differs is their packet loss. The demo agents use a low alert threshold (10 %) so that alerts are easy to see. To see an alert with the default threshold, put some load on the CPU.

## What the dashboard shows
For each agent: TCP connection status, current CPU and memory, a live chart of the last 60 seconds, UDP packets received and lost, the loss percentage, and the last alerts received through TCP.

## Seeing the protocols in Wireshark
Capture on the loopback interface (or the real network interface if agents run on other machines), then use these filters:
- `udp.port == 9999`: the metrics, with no acknowledgement.
- `tcp.port == 9998`: the handshake (SYN, SYN-ACK, ACK), then the registration and alert messages with their ACKs.

## Use of Agentic AI
I built this project with Claude (Anthropic) as an AI development partner. The AI helped design the architecture, write the code and test it: it ran the server and the agents and checked the results (packet loss detected over UDP, alerts received over TCP, data served to the dashboard). I then reviewed the code and ran the demo myself.
