"""Read-only check of the panel server. Makes GET requests only."""
import json, os, urllib.error, urllib.parse, urllib.request

BASE = "https://panel.heavycore.in/api/client/servers/c66be602"
KEY = os.environ.get("PANEL_KEY", "").strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # never forward the key to another address


opener = urllib.request.build_opener(NoRedirect)


def get(path):
    req = urllib.request.Request(BASE + path, headers={
        "Authorization": "Bearer " + KEY,
        "Accept": "application/json",
        "User-Agent": "redox-smp-check",
    })
    try:
        with opener.open(req, timeout=30) as res:
            return json.load(res)
    except urllib.error.HTTPError as err:
        print(f"GET {path or '/'} failed: HTTP {err.code}")
        return None


if not KEY:
    raise SystemExit("PANEL_KEY secret is empty")

info = get("")
if info is None:
    raise SystemExit("Panel did not accept the request")
a = info["attributes"]
print("name:", a.get("name"))
print("docker_image:", a.get("docker_image"))
print("invocation:", a.get("invocation"))
print("limits:", a.get("limits"))
print("egg_features:", a.get("egg_features"))

res = get("/resources")
if res:
    print("state:", res["attributes"].get("current_state"))

startup = get("/startup")
if startup:
    print("docker_images:", startup.get("meta", {}).get("docker_images"))
    for v in startup.get("data", []):
        x = v["attributes"]
        print("variable:", x.get("env_variable"), "| editable:", x.get("is_editable"))

for folder in ["/", "/worlds"]:
    files = get("/files/list?directory=" + urllib.parse.quote(folder, safe=""))
    if files:
        print("--- files in", folder)
        for f in files.get("data", []):
            x = f["attributes"]
            print(("file " if x.get("is_file") else "dir  "), x.get("name"), x.get("size"))
