"""Gera todas as imagens do perfil (tema claro e escuro) seguindo o ESTILO.md.

Uso:  python scripts/gerar_svgs.py
Saída (em assets/, cada uma em -claro.svg e -escuro.svg):
  banner, agora-<cartão>, stack, contato-linkedin, contato-instagram, rodape

Regras:
- O estado padrão de cada elemento é o estado FINAL da animação. Se a animação não rodar
  (ou o leitor pedir menos movimento), a imagem aparece completa.
- Nada externo: logos ficam embutidos (fontes em scripts/logos/, ver FONTES-LOGOS.md).
- Fonte Inter (scripts/fontes/, licença OFL) embutida em cada SVG, só com as letras usadas.
  Larguras de texto medidas na própria Inter e fixadas com textLength.
- Requer fonttools e brotli:  python -m pip install --user fonttools brotli
"""
import base64
import io
import random
import re
import struct
from html import escape
from math import dist
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"
LOGOS = RAIZ / "scripts" / "logos"
FONTES = RAIZ / "scripts" / "fontes"

# ---------------------------------------------------------------- paleta (guia de identidade, 03/12/2026)
CREME = "#FBF6F0"
MARINHO = "#3E3E62"
LAVANDA = "#8B7FD1"         # lavanda escura
LAVANDA_LUZ = "#C8C2F0"     # lavanda (clara): detalhes no fundo escuro
MANTEIGA = "#EACC84"
SALVIA = "#BED7B7"          # com moderação: só a área Infra
ROSA = "#EAB0BF"            # com moderação: só o botão do Instagram
LAVANDA_FUNDA = "#6A5DC4"   # lavanda com contraste para texto pequeno no fundo claro (acessibilidade)
FONTE = "Inter, 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
W = 880  # largura útil do README no GitHub: as imagens aparecem quase em 1:1

TEMAS = {
    "claro": dict(
        card=CREME, borda="#EEE4D6", texto=MARINHO, suave="#5C5C7E", linha=LAVANDA,
        destaque=LAVANDA_FUNDA, marca=MANTEIGA, marca_op=".75", poeira=MARINHO,
        icone_fundo="#ECE8FA", icone=LAVANDA_FUNDA, ponto=LAVANDA, halo_op=".3",
        cartao=CREME, cartao_borda="#EEE4D6", borda_op="1", cartao_texto=MARINHO, cartao_suave="#5C5C7E",
        brilhos=[MANTEIGA, LAVANDA, LAVANDA],
    ),
    "escuro": dict(
        card=MARINHO, borda="#5A5A84", texto=CREME, suave="#D6D1E6", linha=LAVANDA_LUZ,
        destaque=MANTEIGA, marca=LAVANDA, marca_op=".55", poeira=CREME,
        icone_fundo="#3A3866", icone=MANTEIGA, ponto=CREME, halo_op=".2",
        # cartões: marinho arroxeado mais escuro e discreto que o banner, borda lavanda translúcida
        cartao="#2A2A45", cartao_borda=LAVANDA, borda_op=".32", cartao_texto=CREME, cartao_suave="#CBC6DE",
        brilhos=[MANTEIGA, CREME, MANTEIGA],
    ),
}

ASSINATURA = "cada projeto é uma estrela. juntos, formam a minha constelação."

CSS = """
.pisca{animation:piscar var(--d,5s) ease-in-out infinite}
@keyframes piscar{0%,100%{opacity:1}50%{opacity:.3}}
.cintila{transform-box:fill-box;transform-origin:center;animation:cintilar 4.8s ease-in-out infinite}
@keyframes cintilar{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.78);opacity:.7}}
.traco{animation:desenhar var(--t,3s) linear both}
@keyframes desenhar{from{stroke-dashoffset:var(--L)}to{stroke-dashoffset:0}}
.acende{animation:acender .8s ease-out both}
@keyframes acender{from{opacity:.12}to{opacity:1}}
.surge{animation:surgir .9s cubic-bezier(.2,.7,.2,1) both}
@keyframes surgir{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.marca{transform-box:fill-box;transform-origin:left;animation:marcar .9s cubic-bezier(.3,.7,.2,1) both}
@keyframes marcar{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


# ---------------------------------------------------------------- medida de texto
class _Fonte:
    """Lê do .ttf só o necessário (cmap formato 4 + hmtx) para medir larguras."""

    def __init__(self, caminho):
        b = Path(caminho).read_bytes()
        n = struct.unpack(">H", b[4:6])[0]
        tab = {b[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">I", b[20 + 16 * i:24 + 16 * i])[0]
               for i in range(n)}
        self.upm = struct.unpack(">H", b[tab["head"] + 18:tab["head"] + 20])[0]
        nh = struct.unpack(">H", b[tab["hhea"] + 34:tab["hhea"] + 36])[0]
        self.av = [struct.unpack(">H", b[tab["hmtx"] + 4 * i:tab["hmtx"] + 4 * i + 2])[0] for i in range(nh)]
        c = tab["cmap"]
        sub = None
        for i in range(struct.unpack(">H", b[c + 2:c + 4])[0]):
            pid, eid, off = struct.unpack(">HHI", b[c + 4 + 8 * i:c + 12 + 8 * i])
            if pid == 3 and eid == 1:
                sub = c + off
        seg = struct.unpack(">H", b[sub + 6:sub + 8])[0] // 2
        def arr(k):  # endCode, startCode, idDelta, idRangeOffset (há 2 bytes de padding após endCode)
            base = sub + 14 + k * 2 * seg + (2 if k else 0)
            return list(struct.unpack_from(f">{seg}H", b, base))
        self.fim, self.ini, self.delta, self.rof = arr(0), arr(1), arr(2), arr(3)
        self.rof_base = sub + 16 + 6 * seg
        self.b = b

    def glifo(self, ch):
        u = ord(ch)
        for i in range(len(self.fim)):
            if u <= self.fim[i]:
                if u < self.ini[i]:
                    return 0
                if self.rof[i] == 0:
                    return (u + self.delta[i]) & 0xFFFF
                p = self.rof_base + 2 * i + self.rof[i] + 2 * (u - self.ini[i])
                g = struct.unpack(">H", self.b[p:p + 2])[0]
                return (g + self.delta[i]) & 0xFFFF if g else 0
        return 0

    def largura(self, s, tam):
        return sum(self.av[min(self.glifo(ch), len(self.av) - 1)] for ch in s) * tam / self.upm


_ARQ = {400: "Inter-Regular.ttf", 600: "Inter-SemiBold.ttf", 700: "Inter-Bold.ttf", "i": "Inter-Italic.ttf"}
_cache = {}
_uso = {}  # letras usadas por estilo no SVG em construção (vira a fonte embutida)


def largura(s, tam, peso=400, italico=False, ls=0.0):
    chave = "i" if italico else peso
    if chave not in _cache:
        _cache[chave] = _Fonte(FONTES / _ARQ[chave])
    return _cache[chave].largura(s, tam) + ls * max(len(s) - 1, 0)


def fontes_embutidas():
    """@font-face com a Inter cortada só nas letras usadas (woff2 em base64). Zera o registro."""
    from fontTools import subset
    regras = []
    for chave, letras in sorted(_uso.items(), key=lambda kv: str(kv[0])):
        op = subset.Options()
        op.flavor, op.layout_features, op.hinting, op.desubroutinize = "woff2", [], False, True
        op.name_IDs, op.notdef_outline = [], True
        sub = subset.Subsetter(op)
        sub.populate(text="".join(sorted(letras)))
        f = subset.load_font(str(FONTES / _ARQ[chave]), op)
        sub.subset(f)
        buf = io.BytesIO()
        subset.save_font(f, buf, op)
        peso, estilo = (400, "italic") if chave == "i" else (chave, "normal")
        regras.append(f"@font-face{{font-family:Inter;font-weight:{peso};font-style:{estilo};"
                      f"src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff2')}}")
    _uso.clear()
    return "".join(regras)


def texto(x, y, s, tam, cor, peso=400, ancora="start", ls=0.0, italico=False, fixo=True, extra=""):
    _uso.setdefault("i" if italico else peso, set()).update(s)
    attrs = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{tam}"', f'fill="{cor}"']
    if peso != 400:
        attrs.append(f'font-weight="{peso}"')
    if ancora != "start":
        attrs.append(f'text-anchor="{ancora}"')
    if ls:
        attrs.append(f'letter-spacing="{ls}"')
    if italico:
        attrs.append('font-style="italic"')
    if fixo and not ls:
        attrs.append(f'textLength="{largura(s, tam, peso, italico):.1f}" lengthAdjust="spacingAndGlyphs"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{escape(s)}</text>'


def quebrar(s, tam, limite, peso=400):
    linhas, atual = [], ""
    for p in s.split():
        tenta = f"{atual} {p}".strip()
        if largura(tenta, tam, peso) <= limite or not atual:
            atual = tenta
        else:
            linhas.append(atual)
            atual = p
    return linhas + [atual]


# ---------------------------------------------------------------- peças comuns
def svg(w, h, titulo, corpo, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t"><title id="t">{escape(titulo)}</title>'
            f'<style>{fontes_embutidas()}{CSS}</style><defs>{defs}</defs>'
            f'<g font-family="{FONTE}">{corpo}</g></svg>\n')


def brilho4(R):
    """Estrela de 4 pontas (a mesma dos posts do Instagram)."""
    k = R * 0.16
    return (f"M0 {-R:.1f}Q{k:.1f} {-k:.1f} {R:.1f} 0Q{k:.1f} {k:.1f} 0 {R:.1f}"
            f"Q{-k:.1f} {k:.1f} {-R:.1f} 0Q{-k:.1f} {-k:.1f} 0 {-R:.1f}Z")


def comprimento(pts):
    return sum(dist(a, b) for a, b in zip(pts, pts[1:]))


def constelacao(id_, ramos, t, especiais, inicio=0.4, vel=110, raio=3.0):
    """ramos: listas de pontos (o 1º ramo começa em `inicio`; os outros quando a linha chega ao seu
    primeiro ponto). especiais: {ponto: (R, cor)} desenha estrela de 4 pontas.
    A linha pontilhada se desenha via máscara e cada estrela acende quando a linha chega nela."""
    chegada, mascaras, ds = {}, [], []
    for pts in ramos:
        t0 = chegada.get(pts[0], inicio)
        chegada.setdefault(pts[0], t0)
        L = comprimento(pts)
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        ds.append(d)
        mascaras.append(
            f'<path class="traco" d="{d}" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" '
            f'stroke-dasharray="{L + 4:.0f}" style="--L:{L + 4:.0f};--t:{L / vel:.2f}s;animation-delay:{t0:.2f}s"/>')
        acum = 0.0
        for a, b in zip(pts, pts[1:]):
            acum += dist(a, b)
            chegada[b] = min(chegada.get(b, 99), t0 + acum / vel)
    estrelas = []
    for j, (p, tc) in enumerate(sorted(chegada.items(), key=lambda kv: kv[1])):
        x, y = p
        if p in especiais:
            R, cor = especiais[p]
            miolo = (f'<g transform="translate({x} {y})"><g class="cintila" style="animation-delay:{(j * 1.3) % 4.8:.1f}s">'
                     f'<circle r="{R * 1.5:.1f}" fill="{MANTEIGA}" opacity="{t["halo_op"]}"/>'
                     f'<path d="{brilho4(R)}" fill="{cor}"/></g></g>')
        else:
            r = raio * (0.8 + 0.25 * (j % 3))
            miolo = (f'<g class="pisca" style="--d:{4 + (j % 4)}s;animation-delay:{(j * 0.9) % 5:.1f}s">'
                     f'<circle cx="{x}" cy="{y}" r="{r * 2.4:.1f}" fill="{MANTEIGA}" opacity="{t["halo_op"]}"/>'
                     f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{t["ponto"]}"/></g>')
        estrelas.append(f'<g class="acende" style="animation-delay:{max(tc - 0.15, 0):.2f}s">{miolo}</g>')
    defs = f'<mask id="{id_}" maskUnits="userSpaceOnUse">{"".join(mascaras)}</mask>'
    corpo = (f'<path d="{" ".join(ds)}" fill="none" stroke="{t["linha"]}" stroke-width="2.3" stroke-linecap="round" '
             f'stroke-dasharray="0.1 6.5" mask="url(#{id_})"/>' + "".join(estrelas))
    return defs, corpo


def _dist_segmento(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return dist(p, (ax + k * dx, ay + k * dy))


def poeira(t, n, caixa, evitar=(), semente=7, linhas=()):
    """Estrelinhas de fundo, de vários tamanhos, piscando em ritmos diferentes."""
    rng = random.Random(semente)
    x0, y0, x1, y1 = caixa
    out, tent = [], 0
    while len(out) < n and tent < 5000:
        tent += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(a <= x <= c and b <= y <= d for a, b, c, d in evitar):
            continue
        if any(_dist_segmento((x, y), a, b) < 16 for pts in linhas for a, b in zip(pts, pts[1:])):
            continue
        r = rng.choice([0.7, 0.9, 1.1, 1.4, 1.8])
        op = rng.uniform(0.18, 0.5)
        out.append(f'<circle class="pisca" cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{t["poeira"]}" opacity="{op:.2f}" '
                   f'style="--d:{rng.uniform(3, 8):.1f}s;animation-delay:{rng.uniform(0, 6):.1f}s"/>')
    return "".join(out)


# ---------------------------------------------------------------- logos embutidos
def logo(nome, x, y, tam, cor=None):
    """Embute um logo de scripts/logos como <svg> aninhado, com ids prefixados (sem colisão)."""
    src = (LOGOS / f"{nome}.svg").read_text(encoding="utf-8")
    raiz = re.match(r"<svg[^>]*>", src).group(0)
    vb = re.search(r'viewBox="([^"]+)"', raiz)
    if vb:
        vb = vb.group(1)
    else:
        w_, h_ = re.search(r'width="([\d.]+)"', raiz).group(1), re.search(r'height="([\d.]+)"', raiz).group(1)
        vb = f"0 0 {w_} {h_}"
    miolo = src[len(raiz):src.rindex("</svg>")]
    miolo = re.sub(r"<title>.*?</title>", "", miolo, flags=re.S)
    miolo = re.sub(r'id="([^"]+)"', rf'id="{nome}-\1"', miolo)
    miolo = re.sub(r"url\(#([^)]+)\)", rf"url(#{nome}-\1)", miolo)
    miolo = re.sub(r'href="#([^"]+)"', rf'href="#{nome}-\1"', miolo)
    fill = f' fill="{cor}"' if cor else ""
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{tam}" height="{tam}" viewBox="{vb}"{fill}>{miolo}</svg>'


def icone_generico(tipo, x, y, tam, cor):
    """Ícones em linha fina para o que não tem logo oficial (SQL)."""
    desenhos = {
        "sql": '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/><path d="M4.5 5.5v13c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-13M4.5 12c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8"/>',
        "pipeline": '<circle cx="5" cy="12" r="2.4"/><circle cx="19" cy="6" r="2.4"/><circle cx="19" cy="18" r="2.4"/><path d="M7.4 12h4.1c1.8 0 2.4-6 5.1-6M11.5 12c1.8 0 2.4 6 5.1 6"/>',
    }
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="{cor}" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{desenhos[tipo]}</svg>')


# ---------------------------------------------------------------- banner
def banner(tema):
    t = TEMAS[tema]
    H = 330
    A, B, C, D, E = (522, 250), (574, 196), (636, 218), (684, 138), (752, 166)
    F, Hh, I, J = (800, 96), (786, 240), (846, 268), (642, 70)
    ramos = [[A, B, C, D, E, F], [E, Hh, I], [D, J]]
    defs, ceu = constelacao("m", ramos, t,
                            {D: (15, t["brilhos"][0]), F: (10, t["brilhos"][1]), I: (8, t["brilhos"][2])})
    defs += (f'<radialGradient id="luz" cx="700" cy="170" r="260" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="{LAVANDA}" stop-opacity="{".16" if tema == "claro" else ".28"}"/>'
             f'<stop offset="1" stop-color="{LAVANDA}" stop-opacity="0"/></radialGradient>'
             f'<clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>')

    # frase com marca-texto atrás das palavras-chave
    tam, x0, y1, y2 = 19, 48, 230, 262
    frase = []
    for y, partes in ((y1, [("Desenvolvo ", 0), ("sites, sistemas e apps", 1), (",", 0)]),
                      (y2, [("com a base sólida de quem trabalha com ", 0), ("dados", 1), (".", 0)])):
        x = x0
        for s, marcado in partes:
            w = largura(s, tam, 600 if marcado else 400)
            if marcado:
                frase.insert(0, f'<rect class="marca" x="{x - 3:.1f}" y="{y - 8}" width="{w + 6:.1f}" height="11" rx="3" '
                                f'fill="{t["marca"]}" opacity="{t["marca_op"]}" style="animation-delay:{1.0 + 0.5 * (y == y2):.1f}s"/>')
            if s.strip():  # SVG descarta espaço no fim do texto: avança x pela largura medida
                frase.append(texto(x, y, s.rstrip(), tam, t["texto"], peso=600 if marcado else 400))
            x += w

    corpo = f'''<rect width="{W}" height="{H}" rx="20" fill="{t["card"]}" stroke="{t["borda"]}"/>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#luz)"/>
{poeira(t, 60, (14, 12, W - 14, H - 12), evitar=[(30, 70, 495, 280)], linhas=ramos)}</g>
{ceu}
<rect x="48" y="84" width="40" height="4" rx="2" fill="{MANTEIGA}"/>
{texto(48, 122, "FORMADA EM ENGENHARIA DE COMPUTAÇÃO", 12, t["destaque"], peso=600, ls=2.2)}
{texto(46, 180, "Lorhana Roncetti", 50, t["texto"], peso=700)}
{"".join(frase)}'''
    return svg(W, H, "Lorhana Roncetti, formada em Engenharia de Computação. "
                     "Desenvolvo sites, sistemas e apps, com a base sólida de quem trabalha com dados.", corpo, defs)


# ---------------------------------------------------------------- agora
ICONES = {
    "lua": '<path d="M19.5 14.6A8 8 0 1 1 9.4 4.5a6.4 6.4 0 0 0 10.1 10.1z"/><path d="M17.5 3.2v3.6M15.7 5h3.6"/>',
    "agenda": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4M9 15.2l2.1 2.1 4-4.2"/>',
    "rede": '<circle cx="5" cy="7" r="1.9"/><circle cx="5" cy="17" r="1.9"/><circle cx="12" cy="4.5" r="1.9"/>'
            '<circle cx="12" cy="12" r="1.9"/><circle cx="12" cy="19.5" r="1.9"/><circle cx="19" cy="12" r="1.9"/>'
            '<path d="M6.8 6.3l3.4-1.2M6.7 8.1l3.6 2.8M6.7 15.9l3.6-2.8M6.8 17.7l3.4 1.2M13.6 5.6l3.9 4.9M13.9 12h3.2M13.6 18.4l3.9-4.9"/>',
    "selo": '<circle cx="12" cy="9" r="5.6"/><path d="M8.6 13.4 7.2 21l4.8-2.4 4.8 2.4-1.4-7.6"/><path d="m9.7 9 1.6 1.6 3.1-3.2"/>',
}
AGORA = [  # (arquivo, ícone, etiqueta, título, descrição)
    ("lunaris", "lua", "FUNDANDO", "Lunaris Code", "Minha empresa de software e soluções digitais, 100% remoto."),
    ("meuelan", "agenda", "CONSTRUINDO", "Meu Élan", "Agenda com confirmação automática pelo WhatsApp para quem atende com horário marcado."),
    ("ml", "rede", "ESTUDANDO", "Machine learning", "Aprofundando os fundamentos, da teoria à prática."),
    ("dp700", "selo", "PREPARANDO", "Microsoft DP-700", "Certificação Fabric Data Engineer Associate."),
]


LINKS = {"meuelan": "meuelan.com.br"}  # cartões que viram link no README


def agora(tema, i):
    """Um SVG por cartão, para cada um poder ter seu próprio link no README (4 lado a lado = 880px)."""
    t = TEMAS[tema]
    cw, margem = W / 4 - 12, 6
    # todos os cartões com a mesma altura; o do Meu Élan tem uma linha a mais (o link)
    n_linhas = max(len(quebrar(a[-1], 13.5, cw - 40)) + (a[0] in LINKS) for a in AGORA)
    ch = 156 + 19 * (n_linhas - 1) + 8 * bool(LINKS) + 26
    _, ic, rotulo, titulo, desc = AGORA[i]
    linhas = quebrar(desc, 13.5, cw - 40)
    desc_svg = "".join(texto(20, 156 + 19 * k, l, 13.5, t["cartao_suave"]) for k, l in enumerate(linhas))
    if AGORA[i][0] in LINKS:  # deixa claro que o cartão inteiro é clicável
        cor = LAVANDA_FUNDA if tema == "claro" else LAVANDA_LUZ
        y, rot = 156 + 19 * len(linhas) + 8, LINKS[AGORA[i][0]]
        x = 20 + largura(rot, 13.5, 600) + 6
        desc_svg += (texto(20, y, rot, 13.5, cor, peso=600) +
                     f'<path d="M{x:.1f} {y - 1}l7-7M{x + 2:.1f} {y - 8}h5v5" fill="none" stroke="{cor}" '
                     f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
    corpo = (
        f'<g class="surge" style="animation-delay:{0.15 + i * 0.15:.2f}s"><g transform="translate({margem} 1)">'
        f'<rect width="{cw:.1f}" height="{ch}" rx="16" fill="{t["cartao"]}" stroke="{t["cartao_borda"]}" stroke-opacity="{t["borda_op"]}"/>' 
        f'<circle cx="42" cy="46" r="22" fill="{t["icone_fundo"]}"/>'
        f'<svg x="29" y="33" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{t["icone"]}" '
        f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{ICONES[ic]}</svg>'
        f'<g transform="translate({cw - 24:.1f} 26)"><path class="cintila" style="animation-delay:{i * 1.1:.1f}s" '
        f'd="{brilho4(6)}" fill="{MANTEIGA}"/></g>'
        f'{texto(20, 98, rotulo, 10.5, t["destaque"], peso=600, ls=1.6)}'
        f'{texto(20, 126, titulo, 18, t["cartao_texto"], peso=700)}'
        f'{desc_svg}</g></g>')
    return svg(W // 4, ch + 2, f"{rotulo.capitalize()}: {titulo}. {desc}", corpo)


# ---------------------------------------------------------------- stack
AREAS = [  # foco em web e mobile; dados entra como experiência
    ("Web e mobile", "Sites, sistemas e apps, do backend à tela do celular.", "apps",
     [("React Native", "react"), ("Expo", "expo:#000020"), ("TypeScript", "typescript"),
      ("Django", "django"), ("PostgreSQL", "postgresql")]),
    ("Infra", "Nuvem, containers e versionamento.", "infra",
     [("Azure", "azure"), ("Docker", "docker"), ("Git", "git")]),
    ("Experiência em dados", "Pipelines, lakehouse e análise.", "dados",
     [("Microsoft Fabric", "fabric"), ("PySpark", "spark"), ("Python", "python"), ("SQL", "@sql"),
      ("Fivetran", "fivetran"), ("Databricks", "databricks:#FF3621"), ("Power BI", "powerbi")]),
]
CORES_AREA = {
    "claro": {
        "dados": dict(card="#F3F0FC", borda="#E0DAF6", acento=LAVANDA, pilula="#FFFFFF", contorno="#E0DAF6"),
        "apps": dict(card="#FCF5E4", borda="#F1E2BD", acento=MANTEIGA, pilula="#FFFFFF", contorno="#F1E2BD"),
        "infra": dict(card="#EEF5EC", borda="#D5E6D0", acento=SALVIA, pilula="#FFFFFF", contorno="#D5E6D0"),
    },
    "escuro": {
        # marinho arroxeado discreto; a cor da área fica só na barrinha lateral
        "dados": dict(card="#2A2A45", borda=LAVANDA, acento=LAVANDA_LUZ, pilula="#36365A", contorno=LAVANDA),
        "apps": dict(card="#2A2A45", borda=LAVANDA, acento=MANTEIGA, pilula="#36365A", contorno=LAVANDA),
        "infra": dict(card="#2A2A45", borda=LAVANDA, acento=SALVIA, pilula="#36365A", contorno=LAVANDA),
    },
}


def stack(tema):
    t = TEMAS[tema]
    y, partes, n_pil, defs = 1, [], 0, ""
    for i, (area, desc, chave, itens) in enumerate(AREAS):
        c = CORES_AREA[tema][chave]
        # pílulas com quebra de linha automática
        pilulas, px, py, ph = [], 24, 62, 36
        larguras = [46 + largura(n, 14, 600) + 16 for n, _ in itens]
        total = sum(larguras) + 10 * (len(itens) - 1)
        n_linhas = int(-(-total // (W - 48)))
        por_linha = -(-len(itens) // n_linhas)
        for k, ((nome, src), pw) in enumerate(zip(itens, larguras)):
            if k and k % por_linha == 0:
                px, py = 24, py + ph + 10
            if src.startswith("@"):
                ic = icone_generico(src[1:], px + 14, py + 8, 20, t["cartao_texto"])
            else:
                nome_logo, _, cor = src.partition(":")
                if tema == "escuro" and nome_logo in ("expo", "django"):  # logos escuros: versão clara
                    cor = t["cartao_texto"]
                ic = logo(nome_logo, px + 14, py + 8, 20, cor or None)
            pilulas.append(
                f'<g class="surge" style="animation-delay:{0.3 + n_pil * 0.05:.2f}s">'
                f'<rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="{ph}" rx="18" fill="{c["pilula"]}" '
                f'stroke="{c["contorno"]}" stroke-opacity="{".22" if tema == "escuro" else "1"}"/>{ic}{texto(px + 44, py + 23, nome, 14, t["cartao_texto"], peso=600)}</g>')
            px += pw + 10
            n_pil += 1
        ch = py + ph + 22
        tw = largura(area, 18, 700)
        partes.append(
            f'<g transform="translate(0 {y})"><rect width="{W}" height="{ch}" rx="16" fill="{c["card"]}" '
            f'stroke="{c["borda"]}" stroke-opacity="{t["borda_op"]}"/><rect x="24" y="22" width="4" height="22" rx="2" fill="{c["acento"]}"/>'
            f'{texto(38, 40, area, 18, t["cartao_texto"], peso=700)}'
            f'{texto(38 + tw + 14, 40, desc, 13.5, t["cartao_suave"])}'
            f'{"".join(pilulas)}</g>')
        y += ch + 14
    titulo = "Com o que eu trabalho. " + " ".join(f"{a}: {', '.join(n for n, _ in it)}." for a, _, _, it in AREAS)
    return svg(W, y - 13, titulo, "".join(partes), defs)


# ---------------------------------------------------------------- contato
BOTOES = {
    "linkedin": ("LinkedIn", "linkedin"),
    "instagram": ("Instagram", "instagram"),
}


def botao(chave, tema):
    rotulo, ic = BOTOES[chave]
    w, h = 176, 48
    if tema == "claro":
        fundo, cor = (MARINHO, CREME) if chave == "linkedin" else (ROSA, MARINHO)
        borda, icone = "", cor
    else:  # escuro: discreto como os cartões; a cor da marca fica só no ícone
        fundo, cor = "#2A2A45", CREME
        borda = f' stroke="{LAVANDA}" stroke-opacity=".32"'
        icone = LAVANDA_LUZ if chave == "linkedin" else ROSA
    corpo = (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="23.5" fill="{fundo}"{borda}/>'
             f'{logo(ic, 22, 15, 18, icone)}'
             f'{texto(50, 30, rotulo, 15, cor, peso=600)}'
             f'<path d="M{w - 34} 29l7-7M{w - 32} 22h5v5" fill="none" stroke="{icone}" stroke-width="1.6" '
             f'stroke-linecap="round" stroke-linejoin="round" opacity=".8"/>')
    return svg(w, h, f"{rotulo} de Lorhana Roncetti", corpo)


# ---------------------------------------------------------------- rodapé
def rodape(tema):
    """Uma constelação de verdade: 8 estrelas num desenho irregular, com um laço e ramificações,
    espalhada na largura da página com bastante céu vazio em volta. Assinatura centralizada embaixo."""
    t = TEMAS[tema]
    H = 240
    P1, P2, P3, P4 = (128, 134), (246, 86), (372, 118), (470, 40)
    P5, P6, P7, P8 = (562, 102), (686, 66), (522, 168), (792, 124)
    ramos = [[P1, P2, P3, P4, P5, P6, P8], [P3, P5], [P5, P7]]
    defs, ceu = constelacao("r", ramos, t, {P4: (14, t["brilhos"][0]), P6: (8, t["brilhos"][1])},
                            inicio=0.3, vel=130)
    corpo = (poeira(t, 34, (10, 8, W - 10, 172), evitar=[(110, 25, 810, 182)], semente=5, linhas=ramos)
             + poeira(t, 8, (110, 8, 810, 182), evitar=[(100, 30, 820, 180)], semente=9, linhas=ramos)
             + ceu
             + f'<rect x="{W / 2 - 18}" y="190" width="36" height="3" rx="1.5" fill="{MANTEIGA}"/>'
             + texto(W / 2, 222, ASSINATURA, 18, t["texto"], italico=True, ancora="middle", extra='opacity=".9"'))
    return svg(W, H, f"Constelação pontilhada com a frase: {ASSINATURA}", corpo, defs)


# ---------------------------------------------------------------- saída
if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for velho in ASSETS.glob("*.svg"):  # tudo em assets/ é gerado aqui
        velho.unlink()
    for tema in TEMAS:
        saidas = {
            "banner": banner(tema), "stack": stack(tema),
            **{f"agora-{a[0]}": agora(tema, i) for i, a in enumerate(AGORA)},
            "contato-linkedin": botao("linkedin", tema), "contato-instagram": botao("instagram", tema),
            "rodape": rodape(tema),
        }
        for nome, conteudo in saidas.items():
            (ASSETS / f"{nome}-{tema}.svg").write_text(conteudo, encoding="utf-8")
    for f in sorted(ASSETS.glob("*.svg")):
        print(f"{f.name}: {f.stat().st_size / 1024:.1f} KB")
