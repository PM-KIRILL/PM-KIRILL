#!/usr/bin/env python3
"""Generate assets/header.svg: a terminal window that types `figlet PM-KIRILL`
and prints an ASCII block banner with a shadow, CRT glow and scanlines.

Banner cells are drawn as rects (not glyphs) so they line up in every font;
text lines use textLength so they keep their width whatever monospace font
the viewer has.
"""
import re
import sys

GLYPHS = {
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "-": ["....", "....", "....", "####", "....", "....", "...."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
}

W, H = 880, 360
BG, BAR, FG, DIM, ACC, GREEN = "#0d1117", "#161b22", "#c9d1d9", "#6e7681", "#ff8c00", "#3fb950"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono','DejaVu Sans Mono',monospace"
FS, CW = 15, 9.0  # font size and the character width every text line is held to
PAD_X = 32


def banner_cells(word):
    rows = ["" for _ in range(7)]
    for i, ch in enumerate(word):
        g = GLYPHS[ch]
        for r in range(7):
            rows[r] += g[r] + ("." if i < len(word) - 1 else "")
    return rows


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, fill, extra=""):
    """One <text> per word, each placed on the character grid and held to its
    grid width, so spaces never collapse and every font lines up."""
    out = []
    for m in re.finditer(r"\S+", s):
        word = m.group(0)
        wx = float(x) + m.start() * CW
        out.append(f'<text x="{wx:.1f}" y="{y}" fill="{fill}" textLength="{len(word) * CW:.1f}" '
                   f'lengthAdjust="spacingAndGlyphs"{extra}>{esc(word)}</text>')
    return "".join(out)


def typed(x, y, parts, begin, per_char=0.055, ident="t"):
    """A line typed character by character: parts is [(text, color)]."""
    total = sum(len(p) for p, _ in parts)
    width = total * CW
    dur = total * per_char
    # Starts at 0 s on purpose: before `begin` the clip holds width 0, so a
    # viewer without SMIL keeps the base width and sees the whole line.
    end = begin + dur
    keys = [0.0] + [(begin + i * per_char) / end for i in range(total + 1)]
    vals = [0.0] + [i * CW for i in range(total)] + [width + 2]
    out = [f'<clipPath id="{ident}"><rect x="{x}" y="{y - FS}" height="{FS + 6}" width="{width + 2:.1f}">'
           f'<animate attributeName="width" begin="0s" dur="{end:.2f}s" fill="freeze" calcMode="discrete" '
           f'keyTimes="{";".join(f"{k:.4f}" for k in keys)}" '
           f'values="{";".join(f"{v:.1f}" for v in vals)}"/></rect></clipPath>',
           f'<g clip-path="url(#{ident})">']
    cx = x
    for s, color in parts:
        out.append(text(f"{cx:.1f}", y, s, color))
        cx += len(s) * CW
    out.append("</g>")
    return "\n".join(out), begin + dur


def appear(inner, begin):
    # Visible by default; the animation (from 0 s) hides it until `begin`.
    end = begin + 0.15
    return (f'<g>{inner}<animate attributeName="opacity" begin="0s" dur="{end:.2f}s" '
            f'values="0;0;1" keyTimes="0;{begin / end:.4f};1" fill="freeze"/></g>')


def main(out_path):
    parts = []
    prompt = [("kirill@pm-kirill", GREEN), (":", FG), ("~", ACC), ("$ ", FG)]
    plen = sum(len(p) for p, _ in prompt)

    # 1. prompt + typed command
    y = 84
    parts.append(appear("".join(text(f"{PAD_X + sum(len(p) for p, _ in prompt[:i]) * CW:.1f}", y, s, c)
                                for i, (s, c) in enumerate(prompt)), 0.3))
    line, t = typed(PAD_X + plen * CW, y, [("figlet -f blocks PM-KIRILL", FG)], 0.8, ident="cmd")
    parts.append(line)

    # 2. banner, row by row, with a shadow cell offset (+1,+1)
    rows = banner_cells("PM-KIRILL")
    cols = len(rows[0])
    cw, ch = 15.0, 16.0
    bx = (W - (cols + 1) * cw) / 2
    by = y + 26
    filled = {(r, c) for r in range(7) for c in range(cols) if rows[r][c] == "#"}
    shadow = {(r + 1, c + 1) for r, c in filled} - filled
    t += 0.35
    for r in range(8):
        cells = []
        for c in range(cols + 1):
            x0, y0 = bx + c * cw, by + r * ch
            if (r, c) in shadow:
                cells.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw - 1:.1f}" height="{ch - 1:.1f}" fill="url(#shade)"/>')
            if (r, c) in filled:
                cells.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw - 1:.1f}" height="{ch - 2:.1f}" fill="url(#grad)" filter="url(#glow)"/>')
        if cells:
            parts.append(appear("".join(cells), t))
        t += 0.07

    # 3. output lines
    y = by + 8 * ch + 28
    t += 0.25
    info = [
        [("> ", DIM), ("developer", FG), (" · ", DIM), ("discord bots", FG), (" · ", DIM),
         ("hosting", FG), (" · ", DIM), ("arduino", FG)],
        [("> ", DIM), ("location: ", DIM), ("Belarus", ACC), ("   langs: ", DIM), ("ru / en", ACC),
         ("   web: ", DIM), ("pm-kirill.fun", ACC)],
    ]
    for i, segs in enumerate(info):
        line, t = typed(PAD_X, y, segs, t, per_char=0.022, ident=f"info{i}")
        parts.append(line)
        y += 26
        t += 0.15

    # 4. final prompt with a blinking cursor
    y += 8
    parts.append(appear("".join(text(f"{PAD_X + sum(len(p) for p, _ in prompt[:i]) * CW:.1f}", y, s, c)
                                for i, (s, c) in enumerate(prompt))
                        + f'<rect x="{PAD_X + plen * CW:.1f}" y="{y - FS + 2}" width="{CW:.1f}" height="{FS + 2}" fill="{ACC}">'
                          f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.05s" repeatCount="indefinite"/></rect>',
                        t))

    body = "\n".join(parts)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" xml:space="preserve" role="img" aria-label="PM-KIRILL terminal banner">
<title>PM-KIRILL</title>
<defs>
  <linearGradient id="grad" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffb347"/><stop offset="0.55" stop-color="{ACC}"/><stop offset="1" stop-color="#ff5f1f"/>
  </linearGradient>
  <pattern id="shade" width="4" height="4" patternUnits="userSpaceOnUse">
    <rect width="4" height="4" fill="{BG}"/><rect width="2" height="2" fill="#7a3d00"/><rect x="2" y="2" width="2" height="2" fill="#7a3d00"/>
  </pattern>
  <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">
    <rect width="4" height="1" fill="#000" opacity="0.22"/>
  </pattern>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="2.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <radialGradient id="vignette" cx="0.5" cy="0.5" r="0.75">
    <stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.45"/>
  </radialGradient>
  <clipPath id="win"><rect width="{W}" height="{H}" rx="12"/></clipPath>
</defs>
<g clip-path="url(#win)" style="white-space:pre" font-family="{FONT}" font-size="{FS}">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <rect width="{W}" height="38" fill="{BAR}"/>
  <rect y="38" width="{W}" height="1" fill="#30363d"/>
  <circle cx="22" cy="19" r="6.5" fill="#ff5f57"/><circle cx="44" cy="19" r="6.5" fill="#febc2e"/><circle cx="66" cy="19" r="6.5" fill="#28c840"/>
  <text x="{W / 2}" y="24" fill="{DIM}" font-size="13" text-anchor="middle">kirill@pm-kirill: ~ — zsh — 80×24</text>
{body}
  <rect y="39" width="{W}" height="{H - 39}" fill="url(#scan)"/>
  <rect width="{W}" height="{H}" fill="url(#vignette)"/>
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="#30363d"/>
</svg>
'''
    with open(out_path, "w") as f:
        f.write(svg)


if __name__ == "__main__":
    main(sys.argv[1])
