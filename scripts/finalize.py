"""Set the public IP, restart, and allow the owner's gamertag."""
import json, socket, time
import deploy

GAMERTAG = "RedshotOG"


def wait(target):
    for _ in range(36):
        if deploy.state() == target:
            return
        time.sleep(5)
    raise SystemExit("server did not reach " + target)


def power(signal):
    deploy.call("/power", json.dumps({"signal": signal}).encode())


ip = socket.gethostbyname(deploy.HOST)
power("stop")
wait("offline")
print("stopped cleanly")
text = deploy.call("/files/contents?file=server.properties").decode()
lines = [l for l in text.splitlines() if not l.startswith(("server-public-ip=", "transport="))]
lines += ["transport=nethernet", "server-public-ip=" + ip]
deploy.call("/files/write?file=server.properties", ("\n".join(lines) + "\n").encode(), "text/plain")
power("start")
wait("running")
deploy.call("/command", json.dumps({"command": "allowlist add " + GAMERTAG}).encode())
time.sleep(8)
print("allowlist:", deploy.call("/files/contents?file=allowlist.json").decode())
log = deploy.call("/files/contents?file=bedrock-launcher.log").decode()
for line in log.splitlines():
    if any(k in line for k in ("ERROR", "WARN", "Version", "Accepting", "signaling", "Server started", "allowlist", "Allowlist")):
        print("log", line)
print("state:", deploy.state())
