"""NetWatch agent: runs on the machine to monitor.
Sends CPU and memory usage every second over UDP, registers and sends alerts over TCP.

Usage: python agent.py NAME [--server IP] [--loss 0.3] [--alert-cpu 80]
  --loss       share of UDP packets to drop on purpose (simulates a bad network)
  --alert-cpu  CPU percentage above which an alert is sent
"""
import argparse
import json
import random
import socket
import time

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("name")
parser.add_argument("--server", default="127.0.0.1")
parser.add_argument("--loss", type=float, default=0.0)
parser.add_argument("--alert-cpu", type=float, default=80)
args = parser.parse_args()

# TCP: connect (three-way handshake) and register
tcp = socket.create_connection((args.server, 9998))
tcp.sendall((json.dumps({"type": "register", "agent": args.name}) + "\n").encode())
print("server says:", tcp.makefile("r").readline().strip())

# UDP: no connection needed
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

psutil.cpu_percent()   # first call always returns 0, so we call it once before the loop
seq = 0
last_alert = 0
while True:
    time.sleep(1)
    cpu = psutil.cpu_percent()
    mem = psutil.virtual_memory().percent

    # The sequence number increases even when we drop the packet, so the server sees the gap
    if random.random() >= args.loss:
        metrics = {"agent": args.name, "seq": seq, "cpu": cpu, "mem": mem}
        udp.sendto(json.dumps(metrics).encode(), (args.server, 9999))
    seq += 1

    # An alert must never be lost, so it goes over TCP (at most one every 10 seconds)
    if cpu > args.alert_cpu and time.time() - last_alert > 10:
        alert = {"type": "alert", "text": f"CPU at {cpu}%"}
        tcp.sendall((json.dumps(alert) + "\n").encode())
        last_alert = time.time()
