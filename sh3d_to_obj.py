#!/usr/bin/env python3
"""Sweet Home 3D(.sh3d) -> 뷰어용 OBJ/MTL 변환 (Sweet Home 3D 없이).

가구는 .sh3d 안의 모델(OBJ)을 Home.xml 의 위치·크기·각도로 변환해 만든다.
벽·바닥·문·창문은 변하지 않으므로 기존 export.obj(--static)에서 가구 앞부분 그룹을 그대로 가져온다.

사용: python sh3d_to_obj.py <in.sh3d> <static export.obj> <out_dir>
"""
import math, os, sys, zipfile, json
import xml.etree.ElementTree as ET

STATIC_PREFIXES = ("ground", "wall", "room", "frame", "sweethome3d_", "Tour_Fenetre", "Fenetre")


def parse_obj(text):
    """returns (verts, texcoords, normals, groups[(name, mtl, faces[[(vi,ti,ni),...]]) ])"""
    V, T, N, groups = [], [], [], []
    cur = None; mtl = None
    for line in text.splitlines():
        if not line or line[0] == '#':
            continue
        p = line.split()
        if p[0] == 'v':
            V.append(tuple(map(float, p[1:4])))
        elif p[0] == 'vt':
            T.append(tuple(map(float, p[1:3])))
        elif p[0] == 'vn':
            N.append(tuple(map(float, p[1:4])))
        elif p[0] == 'g':
            cur = [p[1] if len(p) > 1 else '', mtl, []]; groups.append(cur)
        elif p[0] == 'usemtl':
            mtl = p[1]
            if cur is None or cur[2]:
                cur = [cur[0] if cur else '', mtl, []]; groups.append(cur)
            else:
                cur[1] = mtl
        elif p[0] == 'f':
            if cur is None:
                cur = ['', mtl, []]; groups.append(cur)
            face = []
            for tok in p[1:]:
                a = tok.split('/') + ['', '']
                face.append(tuple(int(x) - 1 if x else None for x in a[:3]))
            cur[2].append(face)
    return V, T, N, groups


def parse_mtl(text):
    mats, cur = {}, None
    for line in text.splitlines():
        p = line.split()
        if not p or p[0].startswith('#'):
            continue
        if p[0] == 'newmtl':
            cur = p[1]; mats[cur] = []
        elif cur:
            mats[cur].append(line.strip())
    return mats


class Writer:
    def __init__(self):
        self.v, self.vt, self.vn, self.out = [], [], [], []
        self._iv, self._it, self._in = {}, {}, {}

    @staticmethod
    def _idx(arr, cache, val, nd):
        key = tuple(round(c, nd) for c in val)
        if key not in cache:
            arr.append(key); cache[key] = len(arr)
        return cache[key]

    def group(self, name, mtl, faces):
        """faces: [[(xyz, uv|None, n|None), ...], ...] with absolute data"""
        self.out.append(f"g {name}")
        self.out.append(f"usemtl {mtl}")
        for face in faces:
            toks = []
            for xyz, uv, n in face:
                vi = self._idx(self.v, self._iv, xyz, 3)
                ti = str(self._idx(self.vt, self._it, uv, 5)) if uv is not None else ''
                ni = str(self._idx(self.vn, self._in, n, 4)) if n is not None else ''
                toks.append(f"{vi}/{ti}/{ni}" if (ti or ni) else str(vi))
            self.out.append("f " + " ".join(toks))

    def save(self, path, mtllib):
        with open(path, 'w', encoding='utf-8', newline='\n') as o:
            o.write("# lab layout OBJ (sh3d_to_obj.py)\n")
            o.write(f"mtllib {mtllib}\n")
            o.write("".join(f"v {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in self.v))
            o.write("".join(f"vt {u:.5f} {w:.5f}\n" for u, w in self.vt))
            o.write("".join(f"vn {a:.4f} {b:.4f} {c:.4f}\n" for a, b, c in self.vn))
            o.write("\n".join(self.out) + "\n")


def leaf_pieces(root):
    """보이는 가구 조각(그룹은 펼침). doorOrWindow 는 static 쪽에서 가져오므로 제외."""
    out = []

    def walk(e, visible):
        vis = visible and e.get('visible', 'true') != 'false'
        if e.tag == 'furnitureGroup':
            for c in e:
                walk(c, vis)
        elif e.tag == 'pieceOfFurniture' and vis:
            out.append(e)
    for e in root:
        if e.tag in ('furnitureGroup', 'pieceOfFurniture'):
            walk(e, True)
    return out


def convert(sh3d, static_obj, out_dir):
    z = zipfile.ZipFile(sh3d)
    root = ET.fromstring(z.read('Home.xml'))
    os.makedirs(out_dir, exist_ok=True)
    w = Writer(); mtl_lines = ["# lab layout MTL (sh3d_to_obj.py)", ""]

    # 1) 벽·바닥·문·창문: 기존 export 의 앞부분 그룹을 그대로
    sdir = os.path.dirname(static_obj)
    V, T, N, groups = parse_obj(open(static_obj, encoding='utf-8').read())
    smats = parse_mtl(open(os.path.join(sdir, 'export.mtl'), encoding='utf-8').read())
    used = []
    for name, mtl, faces in groups:
        if not name.startswith(STATIC_PREFIXES):
            break
        w.group(name, mtl, [[(V[vi], T[ti] if ti is not None else None, N[ni] if ni is not None else None)
                             for vi, ti, ni in f] for f in faces])
        if mtl and mtl not in used:
            used.append(mtl)
    for m in used:
        mtl_lines += [f"newmtl {m}"] + smats.get(m, []) + [""]

    # 2) 가구: 모델을 크기·각도·위치로 변환
    model_cache, colors = {}, {}
    for idx, e in enumerate(leaf_pieces(root)):
        model = e.get('model')
        if model not in model_cache:
            model_cache[model] = parse_obj(z.read(model).decode('utf-8'))
        mV, mT, mN, mG = model_cache[model]
        xs, ys, zs = zip(*mV)
        mx0, mx1, my0, my1, mz0, mz1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
        f = lambda k, d=0.0: float(e.get(k) or d)
        W, D, H = f('width'), f('depth'), f('height')
        sx = W / (mx1 - mx0) if mx1 > mx0 else 1
        sy = H / (my1 - my0) if my1 > my0 else 1
        sz = D / (mz1 - mz0) if mz1 > mz0 else 1
        cxm, czm = (mx0 + mx1) / 2, (mz0 + mz1) / 2
        a = f('angle'); ca, sa = math.cos(a), math.sin(a)
        px, py, el = f('x'), f('y'), f('elevation')

        def tv(p):
            lx, ly, lz = (p[0] - cxm) * sx, (p[1] - my0) * sy, (p[2] - czm) * sz
            return (px + lx * ca - lz * sa, el + ly, py + lx * sa + lz * ca)

        def tn(n):
            lx, ly, lz = n[0] / sx, n[1] / sy, n[2] / sz
            x, y, zz = lx * ca - lz * sa, ly, lx * sa + lz * ca
            L = math.sqrt(x * x + y * y + zz * zz) or 1
            return (x / L, y / L, zz / L)
        col = (e.get('color') or '00CCCCCC')[-6:]
        mname = colors.setdefault(col, f"c_{col}")
        for gi, (gname, _m, faces) in enumerate(mG):
            w.group(f"p{idx}_{gi}", mname,
                    [[(tv(mV[vi]), mT[ti] if ti is not None else None, tn(mN[ni]) if ni is not None else None)
                      for vi, ti, ni in face] for face in faces])
    for col, m in colors.items():
        r, g, b = (int(col[i:i + 2], 16) / 255 for i in (0, 2, 4))
        mtl_lines += [f"newmtl {m}", "illum 1", f"Ka {r:.4f} {g:.4f} {b:.4f}", f"Kd {r:.4f} {g:.4f} {b:.4f}",
                      "Ks 0.0 0.0 0.0", "Ns 1.0", "d 1.0", ""]
    w.save(os.path.join(out_dir, 'export.obj'), 'export.mtl')
    with open(os.path.join(out_dir, 'export.mtl'), 'w', encoding='utf-8', newline='\n') as o:
        o.write("\n".join(mtl_lines) + "\n")

    # 3) tags.json (build_models.py 와 같은 규칙: 벽 보기 토글에 묶을 가구)
    boxes = []
    for e in root.iter():
        if e.tag not in ("pieceOfFurniture", "doorOrWindow", "furnitureGroup"):
            continue
        n = e.get("name") or ""
        if not any(n.startswith(k) for k in ("화이트보드", "칠판", "upper-wall-")):
            continue
        g = lambda k: float(e.get(k) or 0)
        boxes.append({"name": n, "x": g("x"), "z": g("y"), "elev": g("elevation"),
                      "w": g("width"), "d": g("depth"), "h": g("height"), "angle": g("angle")})
    with open(os.path.join(out_dir, 'tags.json'), 'w', encoding='utf-8') as o:
        json.dump({"wall": boxes}, o, ensure_ascii=False)
    return len(w.v)


if __name__ == '__main__':
    print(convert(*sys.argv[1:4]), 'vertices')
