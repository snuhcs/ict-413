#!/usr/bin/env python3
"""프로젝트 루트의 lab-*.sh3d 를 SH3D(MCP)로 차례로 열어 OBJ로 내보내고 web/model/<버전>/ 에 풀어 둔다.

주의: SH3D 창에 열려 있는 도면이 각 파일로 차례로 교체된다(load_home).
사용: python3 web/build_models.py [--tags-only] [파일이름 일부 ...]   (인자 없으면 전부)
--tags-only: SH3D 없이 tags.json(칠판·회색 띠 위치)만 다시 만든다.
"""
import json, os, re, sys, urllib.request, zipfile, io
import xml.etree.ElementTree as ET

URL = "http://localhost:9877/mcp"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "web", "model")
sid = None


def rpc(method, params=None, id_=1, timeout=300):
    global sid
    body = {"jsonrpc": "2.0", "method": method}
    if id_ is not None:
        body["id"] = id_
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        sid = r.headers.get("Mcp-Session-Id") or sid
        data = r.read().decode()
    return json.loads(data) if data.strip() else None


def call(name, args):
    r = rpc("tools/call", {"name": name, "arguments": args})
    res = r.get("result", {})
    text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    if res.get("isError") or "error" in r:
        raise RuntimeError(f"{name} 실패: {text or r}")
    return text


# 뷰어에서 "벽 보기" 토글에 함께 묶을 가구(이름 기준). OBJ 안에는 가구 이름이 없어서
# Home.xml 의 위치·크기를 tags.json 으로 따로 내보내고, 뷰어가 그 상자 안에 든 메시를 찾는다.
WALL_PIECES = ("화이트보드", "칠판", "upper-wall-")


def write_tags(sh3d, outdir):
    root = ET.fromstring(zipfile.ZipFile(sh3d).read("Home.xml"))
    boxes = []
    for e in root.iter():
        if e.tag not in ("pieceOfFurniture", "doorOrWindow", "furnitureGroup"):
            continue
        n = e.get("name") or ""
        if not any(n.startswith(k) for k in WALL_PIECES):
            continue
        f = lambda k, d=0.0: float(e.get(k) or d)
        boxes.append({"name": n, "x": f("x"), "z": f("y"), "elev": f("elevation"),
                      "w": f("width"), "d": f("depth"), "h": f("height"), "angle": f("angle")})
    with open(os.path.join(outdir, "tags.json"), "w", encoding="utf-8") as o:
        json.dump({"wall": boxes}, o, ensure_ascii=False)


def version_key(path):
    m = re.match(r"lab-v(\d+)", os.path.basename(path))
    return int(m.group(1)) if m else 999


def main():
    tags_only = "--tags-only" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--tags-only"]
    if not tags_only:
      rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                         "clientInfo": {"name": "build_models", "version": "1"}})
      rpc("notifications/initialized", id_=None)
    files = sorted((os.path.join(ROOT, f) for f in os.listdir(ROOT)
                    if re.match(r"lab-.*\.sh3d$", f)), key=version_key)
    if len(sys.argv) > 1:
        files = [f for f in files if any(a in os.path.basename(f) for a in sys.argv[1:])]
    for f in files:
        vid = os.path.basename(f)[:-5]
        d = os.path.join(OUT, vid)
        os.makedirs(d, exist_ok=True)
        zpath = os.path.join(d, "export.zip")
        write_tags(f, d)
        if tags_only:
            continue
        print(f"[{vid}] 불러오는 중…", flush=True)
        call("load_home", {"filePath": f})
        call("export_to_obj", {"filePath": zpath})
        with zipfile.ZipFile(zpath) as z:
            for n in z.namelist():
                base = os.path.basename(n)
                if not base:
                    continue
                if base.lower().endswith(".obj"):
                    base = "export.obj"
                elif base.lower().endswith(".mtl"):
                    base = "export.mtl"
                with open(os.path.join(d, base), "wb") as o:
                    o.write(z.read(n))
        os.remove(zpath)
        print(f"[{vid}] 완료", flush=True)
    # 매니페스트: model/ 아래 export.obj 가 있는 폴더 전부
    vids = sorted((v for v in os.listdir(OUT)
                   if os.path.exists(os.path.join(OUT, v, "export.obj"))),
                  key=lambda v: version_key(v + ".sh3d"))
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as m:
        json.dump([{"id": v, "label": v.replace("lab-", "")} for v in vids], m, ensure_ascii=False, indent=1)
    print("manifest:", vids)


if __name__ == "__main__":
    main()
