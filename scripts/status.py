"""Read-only: server state, launcher log, root files and a Bedrock ping."""
import json
import deploy

print("state:", deploy.state())
for x in json.loads(deploy.call("/resources"))["attributes"]["resources"].items():
    print(x)
try:
    print(deploy.call("/files/contents?file=bedrock-launcher.log").decode("utf-8", "replace")[-6000:])
except Exception as e:
    print("log:", e)
for f in json.loads(deploy.call("/files/list?directory=%2F"))["data"]:
    print(f["attributes"]["name"], f["attributes"]["size"])
print("ping:", deploy.ping())
print("--- server.properties")
for line in deploy.call("/files/contents?file=server.properties").decode().splitlines():
    if line and not line.startswith("#"):
        print(line)
print("--- allocations")
for a in json.loads(deploy.call("/network/allocations"))["data"]:
    x = a["attributes"]
    print("alloc", x.get("port"), "default" if x.get("is_default") else "extra")
import socket
try:
    socket.create_connection((deploy.HOST, deploy.PORT), 5).close()
    print("tcp: open")
except OSError as e:
    print("tcp:", e)
print("--- guide")
for line in deploy.call("/files/contents?file=server.properties").decode().splitlines():
    if any(k in line for k in ("udp-ports", "public-ip", "transport")):
        print("guide", line)
