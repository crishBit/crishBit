"""Shared look for every card: flat dark panel, red square heading, loading bar, staggered reveal."""
BG, RED, DIM, TXT, LINE = "#0d1117", "#ff2d3d", "#8f2430", "#f5e6e8", "#3a1118"
RAMP = ["#1a0a0c", "#5c1a22", "#8f2430", "#c02a3a", "#ff2d3d"]
P = 12  # seconds per loop

def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def rev(name, start, end=93.0):
    """class .name fades in at `start` percent of the loop and resets at the end."""
    return (f".{name}{{opacity:0;animation:{name} {P}s infinite linear}}"
            f"@keyframes {name}{{0%,{start:.2f}%{{opacity:0}}{start+2.5:.2f}%,{end}%{{opacity:1}}98%,100%{{opacity:0}}}}")

def base_css(w, n=24, first=1.7, step=0.17):
    c = (".m{font-family:'Courier New',Consolas,monospace}"
         ".blink{animation:bl 1s infinite steps(1,end)}@keyframes bl{0%,50%{opacity:1}51%,100%{opacity:0}}"
         ".pulse{animation:pu 1.8s infinite ease-in-out}@keyframes pu{0%,100%{opacity:1}50%{opacity:.3}}")
    for i in range(n):
        c += rev(f"r{i}", (first + i * step) / P * 100)
    inner = w - 44
    c += (f".ld{{animation:ld {P}s infinite linear}}@keyframes ld{{0%{{width:0;opacity:1}}13%{{width:{inner}px;opacity:1}}"
          f"16%,100%{{width:{inner}px;opacity:0}}}}"
          f".lt{{animation:lt {P}s infinite linear}}@keyframes lt{{0%,13%{{opacity:1}}14%,100%{{opacity:0}}}}")
    return c

def heading(title, sub, w):
    sx = 58 + len(title) * 10
    return (f'<rect x="22" y="18" width="10" height="10" fill="{RED}"/>'
            f'<text x="42" y="28" class="m" font-size="16" fill="#fff">{title}</text>'
            f'<text x="{sx}" y="28" class="m" font-size="13" fill="{DIM}">{esc(sub)}</text>'
            f'<text x="{w-22}" y="28" class="m lt" font-size="12" fill="{RED}" text-anchor="end">loading...</text>'
            f'<rect x="22" y="38" width="{w-44}" height="1" fill="{LINE}"/>'
            f'<rect class="ld" x="22" y="37" width="0" height="3" fill="{RED}"/>')

def wrap_svg(w, h, label, body, css="", n=24):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<style>{base_css(w, n)}{css}</style><rect width="{w}" height="{h}" rx="8" fill="{BG}"/>{body}</svg>')

def wipe(name, axis, start, full, end=96.0):
    """clip rect that grows from 0 to `full` px (axis 'width' or 'height') after the loader."""
    return (f".{name}{{animation:{name} {P}s infinite linear}}"
            f"@keyframes {name}{{0%,{start:.2f}%{{{axis}:0}}{start+14:.2f}%,{end}%{{{axis}:{full}px}}100%{{{axis}:0}}}}")
