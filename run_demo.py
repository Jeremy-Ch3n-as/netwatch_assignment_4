
import subprocess
import sys
import time
import webbrowser

procs = [subprocess.Popen([sys.executable, "server.py"])]
time.sleep(1)
for name, loss in [("pc-good-network", "0"), ("pc-weak-wifi", "0.3"), ("pc-bad-network", "0.6")]:
    procs.append(subprocess.Popen([sys.executable, "agent.py", name, "--loss", loss, "--alert-cpu", "10"],
                                  stdout=subprocess.DEVNULL))
webbrowser.open("http://localhost:8080")
try:
    procs[0].wait()
except KeyboardInterrupt:
    pass
finally:
    for p in procs:
        p.terminate()
