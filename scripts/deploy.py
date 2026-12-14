"""Upload server.jar, start the server, then report its log and a Bedrock ping."""
import json, os, socket, struct, time, urllib.error, urllib.parse, urllib.request

BASE = "https://panel.heavycore.in/api/client/servers/c66be602"
KEY = os.environ["PANEL_KEY"].strip()
HOST, PORT = "p1.heavycore.in", 25518


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


opener = urllib.request.build_opener(NoRedirect)


def call(path, data=None, ctype="application/json"):
    req = urllib.request.Request(BASE + path, data=data, headers={
        "Authorization": "Bearer " + KEY, "Accept": "application/json",
        "Content-Type": ctype, "User-Agent": "redox-smp-deploy"})
    with opener.open(req, timeout=60) as res:
        return res.read()


def state():
    return json.loads(call("/resources"))["attributes"]["current_state"]


def ping():
    magic = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")
    packet = b"\x01" + struct.pack(">Q", int(time.time())) + magic + struct.pack(">Q", 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(5)
        for _ in range(3):
            try:
                s.sendto(packet, (HOST, PORT))
                return s.recv(2048)[35:].decode("utf-8", "replace")
            except OSError as err:
                last = err
    return f"no reply ({last})"


def main():
    if state() != "offline":
        raise SystemExit("Server is not offline; leaving it alone")
    with open("server.jar", "rb") as f:
        call("/files/write?file=server.jar", f.read(), "application/octet-stream")
    print("uploaded server.jar")
    call("/power", json.dumps({"signal": "start"}).encode())
    print("start sent")

    log = ""
    for attempt in range(36):
        time.sleep(10)
        try:
            log = call("/files/contents?file=bedrock-launcher.log").decode("utf-8", "replace")
        except urllib.error.HTTPError:
            pass
        now = state()
        print("state:", now)
        if "Server started" in log or "ERROR" in log or "exited with code" in log or (now == "offline" and attempt >= 3):
            break
    time.sleep(5)
    print("--- log ---")
    print(log[-6000:])
    print("--- ping ---")
    print(ping())


if __name__ == "__main__":
    main()
