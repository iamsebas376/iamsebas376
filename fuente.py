"""Texto en Inter (OFL, ver fuentes/LICENSE) convertido a trazos SVG. Lector WOFF/TrueType mínimo, sin dependencias."""
import pathlib, struct, zlib

def u(f, b, o): return struct.unpack_from(">" + f, b, o)

class Fuente:
    def __init__(self, ruta):
        b = ruta.read_bytes()
        t = {}
        for i in range(u("H", b, 12)[0]):
            tag, off, comp, orig, _ = u("4sIIII", b, 44 + i*20)
            d = b[off:off+comp]
            t[tag.decode()] = zlib.decompress(d) if comp < orig else d
        self.glyf = t["glyf"]
        n = u("H", t["maxp"], 4)[0]
        if u("h", t["head"], 50)[0]: self.loca = u(f"{n+1}I", t["loca"], 0)
        else: self.loca = [2*v for v in u(f"{n+1}H", t["loca"], 0)]
        nh = u("H", t["hhea"], 34)[0]
        av = [u("H", t["hmtx"], i*4)[0] for i in range(nh)]
        self.av = av + [av[-1]] * (n - nh)
        self.cap = u("h", t["OS/2"], 88)[0]
        self.cmap = self._cmap(t["cmap"])

    def _cmap(self, c):
        for i in range(u("H", c, 2)[0]):
            off = u("I", c, 8 + i*8)[0]
            if u("H", c, off)[0] != 4: continue
            s = u("H", c, off+6)[0] // 2
            fin, ini = u(f"{s}H", c, off+14), u(f"{s}H", c, off+16+2*s)
            delta, pos = u(f"{s}h", c, off+16+4*s), off+16+6*s
            rango = u(f"{s}H", c, pos)
            m = {}
            for k in range(s):
                for x in range(ini[k], min(fin[k], 0xfffe) + 1):
                    if rango[k]:
                        g = u("H", c, pos + 2*k + rango[k] + 2*(x - ini[k]))[0]
                        if g: m[chr(x)] = (g + delta[k]) & 0xffff
                    else: m[chr(x)] = (x + delta[k]) & 0xffff
            return m
        raise ValueError("cmap sin formato 4")

    def trazo(self, g, dx=0, dy=0):
        a, z = self.loca[g], self.loca[g+1]
        if a == z: return ""
        b = self.glyf[a:z]
        nc = u("h", b, 0)[0]
        if nc < 0:  # glifo compuesto (tildes)
            o, d = 10, ""
            while True:
                fl, sub = u("HH", b, o); o += 4
                x, y = u("hh" if fl & 1 else "bb", b, o); o += 4 if fl & 1 else 2
                o += 2 if fl & 8 else 4 if fl & 64 else 8 if fl & 128 else 0
                d += self.trazo(sub, dx+x, dy+y)
                if not fl & 32: return d
        fines = u(f"{nc}H", b, 10)
        o = 10 + 2*nc
        o += 2 + u("H", b, o)[0]
        flags = []
        while len(flags) <= fines[-1]:
            f = b[o]; o += 1
            rep = 1
            if f & 8: rep += b[o]; o += 1
            flags += [f] * rep
        def coords(corto, mismo):
            nonlocal o
            v, out = 0, []
            for f in flags:
                if f & corto: v += b[o] if f & mismo else -b[o]; o += 1
                elif not f & mismo: v += u("h", b, o)[0]; o += 2
                out.append(v)
            return out
        xs = coords(2, 16); ys = coords(4, 32)
        d, ini = "", 0
        for fin in fines:
            p = [(xs[i]+dx, ys[i]+dy, flags[i] & 1) for i in range(ini, fin+1)]
            ini = fin + 1
            medio = lambda p1, p2: ((p1[0]+p2[0]) / 2, (p1[1]+p2[1]) / 2, 1)
            if not p[0][2]: p.insert(0, p[-1] if p[-1][2] else medio(p[0], p[-1]))
            p.append(p[0])
            d += f"M{p[0][0]:g} {p[0][1]:g}"
            ctrl = None
            for q in p[1:]:
                if q[2]:
                    d += f"Q{ctrl[0]:g} {ctrl[1]:g} {q[0]:g} {q[1]:g}" if ctrl else f"L{q[0]:g} {q[1]:g}"
                    ctrl = None
                else:
                    if ctrl:
                        m = medio(ctrl, q); d += f"Q{ctrl[0]:g} {ctrl[1]:g} {m[0]:g} {m[1]:g}"
                    ctrl = q
            d += "Z"
        return d

_DIR = pathlib.Path(__file__).parent / "fuentes"
PESOS = {p: Fuente(_DIR / f"inter-latin-{p}-normal.woff") for p in (500, 700)}
