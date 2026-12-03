#!/usr/bin/env python3
"""Photo -> 3D (Meshy API) : interface web locale + commandes en ligne.

  python meshy_agent.py serve                      -> ouvre http://localhost:8765
  python meshy_agent.py generate photo.jpg [--low-poly 3000] [--quad] [--no-texture] [--pbr] [--pose a-pose]
  python meshy_agent.py remesh TASK_ID --polycount 2000 [--quad]
  python meshy_agent.py rig TASK_ID [--height 1.7]
  python meshy_agent.py animate RIG_TASK_ID ACTION_ID
  python meshy_agent.py status KIND TASK_ID        (KIND = image-to-3d | remesh | rigging | animations)
  python meshy_agent.py download KIND TASK_ID [dossier]

Clé : à coller dans la page (gardée dans cle_meshy.txt) ou variable MESHY_API_KEY (sinon clé de test Meshy : modèles d'exemple, gratuits).
Aucune dépendance : Python 3.8+ seulement.
"""
import argparse, base64, json, mimetypes, os, sys, time, urllib.parse, urllib.request, urllib.error, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = os.environ.get("MESHY_API_BASE", "https://api.meshy.ai/openapi").rstrip("/")
TEST_KEY = "msy_dummy_api_key_for_test_mode_12345678"
KINDS = {"image-to-3d", "remesh", "rigging", "animations"}
HERE = os.path.dirname(os.path.abspath(__file__))


KEY_FILE = os.path.join(HERE, "cle_meshy.txt")


def key():
    if os.environ.get("MESHY_API_KEY"):
        return os.environ["MESHY_API_KEY"]
    try:
        with open(KEY_FILE) as f:
            return f.read().strip() or TEST_KEY
    except OSError:
        return TEST_KEY


def meshy(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {"message": str(e)}


def urls_in(obj, prefix=""):
    """Toutes les URLs d'une tâche, quel que soit le nom du champ (model_urls.glb, rigged_character_fbx_url...)."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(urls_in(v, f"{prefix}{k}."))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(urls_in(v, f"{prefix}{i}."))
    elif isinstance(obj, str) and obj.startswith("http"):
        out[prefix.rstrip(".")] = obj
    return out


# ---------- paramètres des tâches (communs à l'interface et à la ligne de commande) ----------

def image_body(image_url, low_poly=0, quad=False, texture=True, pbr=False, pose="", texture_prompt="", texture_image=""):
    b = {"image_url": image_url, "ai_model": "latest", "should_texture": texture,
         "enable_pbr": pbr, "topology": "quad" if quad else "triangle"}
    if low_poly:
        b.update(should_remesh=True, target_polycount=int(low_poly))
    if pose:
        b["pose_mode"] = pose          # "a-pose" / "t-pose" : facilite le rig
    if texture_prompt:
        b["texture_prompt"] = texture_prompt
    if texture_image:
        b["texture_image_url"] = texture_image
    return b


def file_to_data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def wait(kind, task_id):
    while True:
        code, t = meshy("GET", f"/v1/{kind}/{task_id}")
        st = t.get("status", "?")
        print(f"\r{kind} {task_id} : {st} {t.get('progress', 0)}%   ", end="", flush=True)
        if code >= 400 or st in ("SUCCEEDED", "FAILED", "CANCELED", "EXPIRED"):
            print()
            return t
        time.sleep(5)


def start(kind, body):
    code, r = meshy("POST", f"/v1/{kind}", body)
    if code >= 400 or "result" not in r:
        sys.exit(f"Erreur Meshy ({code}) : {r.get('message', r)}")
    print("Tâche :", r["result"])
    t = wait(kind, r["result"])
    for name, u in urls_in(t).items():
        print(f"  {name}: {u}")
    return t


# ---------- serveur web local ----------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, payload, ctype="application/json", extra=None):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        parts = u.path.strip("/").split("/")
        if u.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/api/info":
            return self.send(200, {"testMode": key() == TEST_KEY})
        if len(parts) == 3 and parts[0] == "api" and parts[1] in KINDS:
            code, r = meshy("GET", f"/v1/{parts[1]}/{urllib.parse.quote(parts[2])}")
            r["_urls"] = urls_in(r)
            return self.send(code, r)
        if u.path == "/file":   # fichiers Meshy relayés (évite les blocages CORS du navigateur)
            q = urllib.parse.parse_qs(u.query)
            src = q.get("url", [""])[0]
            host = urllib.parse.urlparse(src).hostname or ""
            if not src.startswith("https://") or not (host == "meshy.ai" or host.endswith(".meshy.ai")):
                return self.send(400, {"message": "URL refusée"})
            with urllib.request.urlopen(src, timeout=120) as r:
                data, ctype = r.read(), r.headers.get("Content-Type", "application/octet-stream")
            extra = {"Content-Disposition": f'attachment; filename="{q["dl"][0]}"'} if "dl" in q else None
            return self.send(200, data, ctype, extra)
        self.send(404, {"message": "introuvable"})

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "api" or parts[1] not in KINDS | {"key"}:
            return self.send(404, {"message": "introuvable"})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if parts == ["api", "key"]:   # clé collée dans la page -> cle_meshy.txt, à côté du script
            with open(KEY_FILE, "w") as f:
                f.write(str(body.get("key", "")).strip())
            return self.send(200, {"testMode": key() == TEST_KEY})
        code, r = meshy("POST", f"/v1/{parts[1]}", body)
        self.send(code, r)


def serve(port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://localhost:{port}"
    print(f"Photo -> 3D : {url}" + ("   (MODE TEST : colle ta clé Meshy dans la page)" if key() == TEST_KEY else ""))
    try:
        webbrowser.open(url)
    except Exception:
        pass
    srv.serve_forever()


def main():
    p = argparse.ArgumentParser(description="Photo -> 3D avec Meshy")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8765)
    g = sub.add_parser("generate"); g.add_argument("photo")
    g.add_argument("--low-poly", type=int, default=0, metavar="POLYS")
    g.add_argument("--quad", action="store_true"); g.add_argument("--no-texture", action="store_true")
    g.add_argument("--pbr", action="store_true"); g.add_argument("--pose", choices=["a-pose", "t-pose"], default="")
    g.add_argument("--texture-prompt", default="")
    r = sub.add_parser("remesh"); r.add_argument("task_id"); r.add_argument("--polycount", type=int, default=3000)
    r.add_argument("--quad", action="store_true")
    rg = sub.add_parser("rig"); rg.add_argument("task_id"); rg.add_argument("--height", type=float, default=1.7)
    a = sub.add_parser("animate"); a.add_argument("rig_task_id"); a.add_argument("action_id", type=int)
    st = sub.add_parser("status"); st.add_argument("kind", choices=sorted(KINDS)); st.add_argument("task_id")
    d = sub.add_parser("download"); d.add_argument("kind", choices=sorted(KINDS)); d.add_argument("task_id")
    d.add_argument("dossier", nargs="?", default=".")
    o = p.parse_args()

    if key() == TEST_KEY and o.cmd != "serve":
        print("MODE TEST (pas de MESHY_API_KEY) : Meshy renvoie des modèles d'exemple.")
    if o.cmd == "serve":
        serve(o.port)
    elif o.cmd == "generate":
        img = o.photo if o.photo.startswith("http") else file_to_data_uri(o.photo)
        start("image-to-3d", image_body(img, o.low_poly, o.quad, not o.no_texture, o.pbr, o.pose, o.texture_prompt))
    elif o.cmd == "remesh":
        start("remesh", {"input_task_id": o.task_id, "target_polycount": o.polycount,
                         "topology": "quad" if o.quad else "triangle", "target_formats": ["glb", "fbx", "obj"]})
    elif o.cmd == "rig":
        start("rigging", {"input_task_id": o.task_id, "height_meters": o.height})
    elif o.cmd == "animate":
        start("animations", {"rig_task_id": o.rig_task_id, "action_id": o.action_id})
    elif o.cmd == "status":
        print(json.dumps(meshy("GET", f"/v1/{o.kind}/{o.task_id}")[1], indent=2))
    elif o.cmd == "download":
        os.makedirs(o.dossier, exist_ok=True)
        t = meshy("GET", f"/v1/{o.kind}/{o.task_id}")[1]
        for name, u in urls_in(t).items():
            ext = os.path.splitext(urllib.parse.urlparse(u).path)[1] or ".bin"
            dest = os.path.join(o.dossier, f"{o.task_id[:8]}_{name.replace('.', '_')}{ext}")
            urllib.request.urlretrieve(u, dest)
            print("->", dest)


if __name__ == "__main__":
    main()
