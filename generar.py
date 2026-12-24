"""Genera los SVG pixel art del perfil, el README.md y una vista previa local."""
import base64, html, json, subprocess, pathlib, random
from logos import logos, icono
from fuente import PESOS

RAIZ = pathlib.Path(__file__).parent
W = 830
# las contribuciones viven en la rama "datos" (un solo commit) para no llenar main
RAW_DATOS = "https://raw.githubusercontent.com/iamsebas376/iamsebas376/datos/"

def carpeta(nombre): return RAIZ/("datos" if nombre == "stats" else "assets")

# ---------- fuente bitmap 5x7 (sin fuentes externas: GitHub no las carga) ----------
G = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", """
01110 10001 10001 11111 10001 10001 10001|11110 10001 11110 10001 10001 10001 11110|01110 10001 10000 10000 10000 10001 01110|11110 10001 10001 10001 10001 10001 11110|11111 10000 11110 10000 10000 10000 11111|11111 10000 11110 10000 10000 10000 10000|01110 10001 10000 10111 10001 10001 01110|10001 10001 11111 10001 10001 10001 10001|01110 00100 00100 00100 00100 00100 01110|00111 00010 00010 00010 10010 10010 01100|10001 10010 10100 11000 10100 10010 10001|10000 10000 10000 10000 10000 10000 11111|10001 11011 10101 10101 10001 10001 10001|10001 11001 10101 10011 10001 10001 10001|01110 10001 10001 10001 10001 10001 01110|11110 10001 10001 11110 10000 10000 10000|01110 10001 10001 10001 10101 10010 01101|11110 10001 10001 11110 10100 10010 10001|01111 10000 10000 01110 00001 00001 11110|11111 00100 00100 00100 00100 00100 00100|10001 10001 10001 10001 10001 10001 01110|10001 10001 10001 10001 10001 01010 00100|10001 10001 10001 10101 10101 11011 10001|10001 10001 01010 00100 01010 10001 10001|10001 10001 01010 00100 00100 00100 00100|11111 00001 00010 00100 01000 10000 11111|01110 10001 10011 10101 11001 10001 01110|00100 01100 00100 00100 00100 00100 01110|01110 10001 00001 00110 01000 10000 11111|11110 00001 00001 01110 00001 00001 11110|00010 00110 01010 10010 11111 00010 00010|11111 10000 11110 00001 00001 10001 01110|00110 01000 10000 11110 10001 10001 01110|11111 00001 00010 00100 01000 01000 01000|01110 10001 10001 01110 10001 10001 01110|01110 10001 10001 01111 00001 00010 01100
""".strip().split("|")))
G.update({k: v for k, v in {
    " ": "00000 "*7, ".": "00000 00000 00000 00000 00000 01100 01100", ",": "00000 00000 00000 00000 01100 00100 01000",
    ":": "00000 01100 01100 00000 01100 01100 00000", "-": "00000 00000 00000 11111 00000 00000 00000",
    "+": "00000 00100 00100 11111 00100 00100 00000", "#": "01010 01010 11111 01010 11111 01010 01010",
    "/": "00001 00001 00010 00100 01000 10000 10000", "?": "01110 10001 00001 00110 00100 00000 00100",
    "¿": "00100 00000 00100 01100 10000 10001 01110", "!": "00100 00100 00100 00100 00100 00000 00100",
    "|": "00100 00100 00100 00100 00100 00100 00100", "▶": "10000 11000 11100 11110 11100 11000 10000",
    "★": "00100 00100 11111 01110 01110 11011 10001", "♪": "00110 00101 00100 00100 01100 11100 01000",
    "·": "00000 00000 00000 01100 01100 00000 00000", "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
}.items()})
# texto en Inter; s conserva la escala de antes: la mayúscula mide 7*s px
SIMBOLOS = {"▶": "M0 0L6 3.5L0 7Z", "★": "M3.5 0L4.6 2.3L7 2.6L5.2 4.3L5.700 7L3.5 5.6L1.3 7L1.8 4.3L0 2.600L2.4 2.300Z"}

def peso(s): return 700 if s >= 3 else 500

def avance(c, f, s):
    if c in SIMBOLOS: return 7*s
    return f.av[f.cmap[c]] * 7*s / f.cap

def ancho(t, s): return round(sum(avance(c, PESOS[peso(s)], s) for c in t))

def texto(t, x, y, s, color, centro=False, extra=""):
    if centro: x -= ancho(t, s) // 2
    f = PESOS[peso(s)]
    k = 7*s / f.cap
    d = []
    for c in t:
        if c in SIMBOLOS:
            d.append(f'<path transform="translate({x:.1f} {y}) scale({s})" d="{SIMBOLOS[c]}"/>')
        elif (trazo := f.trazo(f.cmap[c])):
            d.append(f'<path transform="translate({x:.1f} {y+7*s}) scale({k:.5f} {-k:.5f})" d="{trazo}"/>')
        x += avance(c, f, s)
    return f'<g fill="{color}" shape-rendering="geometricPrecision" {extra}>{"".join(d)}</g>'

def rect(x, y, w, h, c, extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" {extra}/>'

def caja(x, y, w, h, t, s=4):
    """Panel con borde de diálogo RPG (esquinas recortadas)."""
    return (rect(x+s, y, w-2*s, h, t["borde"]) + rect(x, y+s, w, h-2*s, t["borde"])
            + rect(x+s, y+s, w-2*s, h-2*s, t["panel"]))

TEMAS = {
    "oscuro": dict(fondo="#151b23", panel="#151b23", borde="#465063", txt="#e8eaf2", tenue="#a5adc2", oro="#f8dfae", rosa="#f4bccb", cian="#b7d6f2", verde="#b9e2c4", vacio="#262e3a", suelo="#262e3a"),
    "claro": dict(fondo="#fdfaf5", panel="#fffdf9", borde="#d6cfe4", txt="#3f3d56", tenue="#72708c", oro="#a8844a", rosa="#bd6f89", cian="#5a82ad", verde="#5d9471", vacio="#ece8f1", suelo="#dcd6e6"),
}

ESTILO = """<style>
.flota{animation:flota 1.6s steps(2) infinite}@keyframes flota{50%{transform:translateY(-6px)}}
.parpadea{animation:parpadea 1.1s steps(1) infinite}@keyframes parpadea{50%{opacity:0}}
.nota{animation:sube 3s steps(12) infinite;opacity:0}@keyframes sube{0%{transform:translateY(12px);opacity:0}20%{opacity:1}100%{transform:translateY(-44px);opacity:0}}
@media (prefers-reduced-motion:reduce){.flota,.parpadea,.nota{animation:none;opacity:1}}
</style>"""

def svg(alto, cuerpo, titulo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{alto}" viewBox="0 0 {W} {alto}" shape-rendering="crispEdges" role="img">'
            f'<title>{html.escape(titulo)}</title>{ESTILO}{cuerpo}</svg>')

def banner(t):
    foto = base64.b64encode((RAIZ/"assets"/"portada.png").read_bytes()).decode()
    osc = TEMAS["oscuro"]  # la portada es oscura: el banner es igual en los dos temas
    c = rect(0, 0, W, 320, osc["fondo"])
    c += f'<image href="data:image/png;base64,{foto}" x="0" y="-36" width="830" height="356"/>'
    c += texto("Sebas", 330, 70, 13, osc["rosa"])
    c += texto("Full Stack Developer", 330, 182, 4, osc["cian"])
    c += texto("Colombia", 330, 224, 3, osc["oro"])
    c += texto("▶ Press start", 330, 268, 2, osc["txt"], extra='class="parpadea"')
    return svg(320, c, "Sebas, Full Stack Developer, Colombia")

def titulo(t, nombre):
    c = texto("▶", 4, 16, 3, t["rosa"]) + texto(nombre, 32, 16, 3, t["txt"])
    x = 32 + ancho(nombre, 3) + 16
    c += "".join(rect(i, 24, 8, 4, t["vacio"]) for i in range(x, W-8, 16))
    return svg(52, c, nombre)

# nombre, sigla, color
INVENTARIO = {
    "Frontend": [("Angular","NG","#dd0031"),("TypeScript","TS","#3178c6"),("JavaScript","JS","#f0db4f"),("React","RE","#149eca"),("PrimeNG","PN","#e23237"),
                 ("RxJS","RX","#b7178c"),("NgRx","NR","#ba2bd2"),("Zustand","ZU","#8d6e53"),("Astro","AS","#ff5d01"),("Tailwind","TW","#06b6d4"),
                 ("SCSS","SC","#cc6699"),("AngularJS","A1","#a6120d"),("HTML","H5","#e34f26"),("CSS","C3","#663399")],
    "Arquitectura": [("Module Fed.","MF","#8ed6fb"),("Nx","NX","#143055"),("Storybook","SB","#ff4785"),("Vite","VI","#646cff")],
    "Backend y datos": [("Java","JV","#ed8b00"),("Spring Boot","SP","#6db33f"),("Python","PY","#3776ab"),("Node.js","ND","#5fa04e"),
                        ("PostgreSQL","PG","#4169e1"),("Supabase","SU","#3ecf8e"),("Prisma","PR","#2d3748"),("AWS","AW","#ff9900")],
    "Sistemas": [("C++","C+","#00599c"),("CMake","CM","#064f8c")],
    "Testing": [("Vitest","VT","#6e9f18"),("Jest","JE","#c21325"),("Playwright","PW","#2ead33"),("JUnit","JU","#25a162")],
    "Herramientas": [("Git","GI","#f05032"),("GitHub","GH","#57606a"),("GitLab","GL","#fc6d26"),("Docker","DK","#2496ed"),("Podman","PD","#892ca0"),
                     ("Figma","FG","#f24e1e"),("Vercel","VC","#444444"),("PowerShell","PS","#5391fe"),("Tag Manager","GT","#4285f4")],
    "IA": [("Claude Code","CC","#d97757"),("Codex","CX","#10a37f"),("Antigravity","AG","#4285f4"),("OpenCode","OC","#6b7280"),("MCP","MC","#b45309")],
}

LOGOS = logos(G)

def inventario(t, cat, items):
    cols, cw, ch = 4, 207, 56
    filas = -(-len(items)//cols)
    c = texto(cat, 4, 10, 2, t["oro"])
    for i in range(filas*cols):
        x, y = (i % cols)*cw, 34 + (i//cols)*ch
        c += caja(x+2, y, cw-6, ch-6, t)
        if i < len(items):
            n, s, col = items[i]
            c += icono(LOGOS[n], x+12, y+5, 2)
            if ancho(n, 2) <= cw-68: c += texto(n, x+59, y+18, 2, t["txt"])
            else:
                a, b = n.split(" ") if " " in n else (n, "")
                c += texto(a, x+59, y+9, 2, t["txt"]) + texto(b, x+59, y+28, 2, t["txt"])
    return svg(34 + filas*ch, c, f"{cat}: " + ", ".join(i[0] for i in items))

def calendario():
    q = "{user(login:\"iamsebas376\"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"
    r = subprocess.run(["gh", "api", "graphql", "-f", "query="+q], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def stats(t, cal):
    semanas = cal["weeks"][-53:]
    total = cal["totalContributions"]
    activos = sum(d["contributionCount"] > 0 for s in semanas for d in s["contributionDays"])
    c = caja(0, 4, W, 190, t) + texto(f"{total} contribuciones", 24, 24, 3, t["verde"]) + texto(f"{activos} días activos", W-24-ancho(f"{activos} días activos", 2), 28, 2, t["tenue"])
    tope = max(1, max(d["contributionCount"] for s in semanas for d in s["contributionDays"]))
    for i, s in enumerate(semanas):
        for j, d in enumerate(s["contributionDays"]):
            n = d["contributionCount"]
            x, y = 24 + i*15, 60 + j*15
            c += rect(x, y, 12, 12, t["vacio"])
            if n: c += rect(x, y, 12, 12, t["verde"], f'opacity="{min(1, .4 + .6*(n/tope)**.5):.2f}"')
    fecha = max((d["date"] for s in semanas for d in s["contributionDays"] if d["contributionCount"]), default="-")
    c += texto(f"Último año · última actividad {fecha}", 24, 174, 1, t["tenue"])
    return svg(200, c, f"{total} contribuciones en el último año")

def pie(t):
    c = caja(0, 4, W, 110, t) + texto("¿Continue?", W//2, 30, 4, t["oro"], centro=True)
    c += texto("▶ LinkedIn: in/iamsebas376", W//2, 80, 2, t["txt"], centro=True, extra='class="parpadea"')
    return svg(120, c, "Continue? LinkedIn: in/iamsebas376")

def slug(s): return s.lower().replace(" ", "-").replace("+", "p").replace("í", "i")

def main():
    cal = calendario()
    if not cal["totalContributions"]:  # con el perfil privado la API devuelve 0: mejor conservar lo publicado
        print("::warning::Sin acceso a las contribuciones (perfil privado). No se cambia nada.")
        return
    piezas = [("banner", lambda t: banner(t), "Sebas · Full Stack Developer")]
    def tit(n): piezas.append((f"titulo-{slug(n)}", lambda t, n=n: titulo(t, n), n))
    tit("Inventario")
    for cat, items in INVENTARIO.items():
        piezas.append((f"inv-{slug(cat)}", lambda t, c=cat, i=items: inventario(t, c, i), f"{cat}: " + ", ".join(i[0] for i in items)))
    tit("Stats"); piezas.append(("stats", lambda t: stats(t, cal), "Contribuciones del último año"))
    piezas.append(("pie", pie, "LinkedIn de iamsebas376"))

    (RAIZ/"assets").mkdir(exist_ok=True)
    (RAIZ/"datos").mkdir(exist_ok=True)
    md = ["<!-- Generado por generar.py: no editar a mano -->"]
    for nombre, f, alt in piezas:
        for tema, t in TEMAS.items():
            (carpeta(nombre)/f"{nombre}-{tema}.svg").write_text(f(t), encoding="utf-8")
        base = RAW_DATOS if nombre == "stats" else "./assets/"
        img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{base}{nombre}-oscuro.svg">'
               f'<img alt="{html.escape(alt)}" src="{base}{nombre}-claro.svg" width="100%"></picture>')
        if nombre == "pie": img = f'<a href="https://linkedin.com/in/iamsebas376">{img}</a>'
        md.append(img)
    (RAIZ/"README.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")

    # vista previa: tema forzado, mismo orden que el README
    for tema, fondo in (("oscuro", "#0d1117"), ("claro", "#ffffff")):
        cuerpo = "".join(f'<img src="data:image/svg+xml;base64,{base64.b64encode((carpeta(n)/f"{n}-{tema}.svg").read_bytes()).decode()}" style="display:block;width:100%;margin-bottom:16px">' for n, _, _ in piezas)
        otro = "claro" if tema == "oscuro" else "oscuro"
        (RAIZ/f"vista-{tema}.html").write_text(
            f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Vista previa del perfil</title>'
            f'<body style="margin:0;background:{fondo};font-family:sans-serif"><p style="text-align:center"><a style="color:#4493f8" href="vista-{otro}.html">Ver tema {otro}</a></p>'
            f'<main style="max-width:{W}px;margin:auto;padding:16px">{cuerpo}</main>', encoding="utf-8")
    print("ok", len(piezas), "piezas")

if __name__ == "__main__":
    main()
