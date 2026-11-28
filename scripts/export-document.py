#!/usr/bin/env python3
"""Argus exporter: convert the consolidated Markdown into HTML, DOCX or PDF.

  export-document.py INPUT.md --format html|docx|pdf [--output FILE] [--title T]

- html: built in (stdlib only). Self-contained page with the Argus frame (header band,
        sidebar table of contents, light/dark theme, footer tag). Mermaid diagrams render
        in the browser via a version-pinned script from cdn.jsdelivr.net; offline, the
        diagram source stays visible as a code block.
- docx / pdf: use `pandoc` ONLY if already installed (never installed by Argus). Exit code 3 if
        unavailable, so the agent can fall back to another available tool (e.g. a docx skill)
        or tell the user. Mermaid blocks appear as code unless pre-rendered.
Read-only on input; writes only the output file.
"""
import argparse, html, os, re, shutil, subprocess, sys, datetime

FOOT = "#made with Argus"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.0/dist/mermaid.min.js"


def inline(s):
    codes = []
    def keep(m): codes.append(m.group(1)); return f"\0{len(codes)-1}\0"
    s = re.sub(r"`([^`]+)`", keep, s)
    s = html.escape(s, quote=False)
    s = re.sub(r"&lt;(/?(?:sub|sup|br|a|b|i|em|strong|kbd)(?:\s[^&]*?)?/?)&gt;", lambda m: "<" + html.unescape(m.group(1)) + ">", s)
    s = re.sub(r'&lt;a id="([\w-]+)"&gt;&lt;/a&gt;', r'<a id="\1"></a>', s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img alt="\1" src="\2">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub(r"\0(\d+)\0", lambda m: "<code>" + html.escape(codes[int(m.group(1))]) + "</code>", s)


def slugify(t):
    return re.sub(r"[^\w\s-]", "", re.sub(r"<[^>]+>", "", t).lower()).strip().replace(" ", "-")


def convert(md):
    lines = md.splitlines(); out = []; toc = []; i = 0; used = {}
    while i < len(lines):
        ln = lines[i]; st = ln.strip()
        m = re.match(r"^(```|~~~)\s*([\w-]*)", st)
        if m:
            lang = m.group(2); buf = []; i += 1
            while i < len(lines) and not lines[i].strip().startswith(m.group(1)):
                buf.append(lines[i]); i += 1
            i += 1; code = "\n".join(buf)
            if lang == "mermaid": out.append(f'<pre class="mermaid">{html.escape(code)}</pre>')
            else: out.append(f'<pre><code class="lang-{lang}">{html.escape(code)}</code></pre>')
            continue
        if st.startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]: i += 1
            i += 1; continue
        if re.match(r"^<a id=\"[\w-]+\"></a>$", st): out.append(st); i += 1; continue
        h = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
        if h:
            lvl = len(h.group(1)); txt = h.group(2); sl = slugify(txt); n = used.get(sl, 0); used[sl] = n + 1
            hid = sl if n == 0 else f"{sl}-{n}"
            if lvl <= 2: toc.append((lvl, txt, hid))
            out.append(f'<h{lvl} id="{hid}">{inline(txt)}</h{lvl}>'); i += 1; continue
        if re.match(r"^(-{3,}|\*{3,})$", st): out.append("<hr>"); i += 1; continue
        if st.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i])); i += 1
            out.append("<blockquote>" + "<br>".join(inline(b) for b in buf) + "</blockquote>"); continue
        if "|" in st and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", lines[i + 1]):
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            head = cells(ln); i += 2; rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(cells(lines[i])); i += 1
            t = "<div class='tw'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in rows: t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>"); continue
        lm = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", ln)
        if lm:
            tag = "ol" if lm.group(2)[0].isdigit() else "ul"; items = []
            while i < len(lines) and re.match(r"^\s*([-*+]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*+]|\d+\.)\s+", "", lines[i])); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        if not st: i += 1; continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,6}\s|```|~~~|>|\s*([-*+]|\d+\.)\s|-{3,}$|<!--)", lines[i]) :
            buf.append(lines[i].strip()); i += 1
        if not buf: buf = [st]; i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out), toc


CSS = """
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1c2230;--muted:#5d6779;--line:#dfe3ea;--accent:#2f5bea;--code:#f0f2f6;--band:#14213d;--bandink:#fff}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0f1420;--panel:#171e2e;--ink:#e6e9f0;--muted:#9aa5b8;--line:#2a3347;--accent:#7b9bff;--code:#1f2840;--band:#0b1020}}
:root[data-theme=dark]{--bg:#0f1420;--panel:#171e2e;--ink:#e6e9f0;--muted:#9aa5b8;--line:#2a3347;--accent:#7b9bff;--code:#1f2840;--band:#0b1020}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header.band{background:var(--band);color:var(--bandink);padding:28px 24px}
header.band .in{max-width:1180px;margin:0 auto}
header.band h1{margin:0 0 6px;font-size:1.7rem}header.band p{margin:0;opacity:.8;font-size:.9rem}
.wrap{display:grid;grid-template-columns:270px minmax(0,1fr);gap:28px;max-width:1180px;margin:0 auto;padding:24px 16px}
nav.toc{position:sticky;top:16px;align-self:start;max-height:calc(100vh - 32px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;font-size:.88rem}
nav.toc a{display:block;color:var(--muted);text-decoration:none;padding:3px 0}nav.toc a:hover{color:var(--accent)}nav.toc a.l2{padding-left:14px}
nav.toc strong{display:block;margin-bottom:6px}
main{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:8px 36px 28px;min-width:0}
h1,h2,h3,h4{line-height:1.25}h2{border-bottom:1px solid var(--line);padding-bottom:6px;margin-top:2.2em}
a{color:var(--accent)}code{background:var(--code);padding:1px 6px;border-radius:5px;font-size:.88em}
pre{background:var(--code);padding:14px;border-radius:8px;overflow:auto}pre code{background:none;padding:0}
pre.mermaid{background:var(--panel);border:1px solid var(--line);text-align:center}
blockquote{margin:1em 0;padding:10px 16px;border-left:4px solid var(--accent);background:var(--code);border-radius:0 8px 8px 0;color:var(--muted)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.92rem}th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}th{background:var(--code)}
hr{border:0;border-top:1px solid var(--line);margin:2em 0}
footer.tag{max-width:1180px;margin:0 auto;padding:8px 16px 28px;text-align:right;color:var(--muted);font-size:.72rem}
@media(max-width:860px){.wrap{grid-template-columns:1fr}nav.toc{position:static;max-height:none}main{padding:4px 16px 20px}}
@media print{nav.toc{display:none}.wrap{display:block}body{background:#fff}}
"""


def build_html(md, title):
    body, toc = convert(md)
    nav = "".join(f'<a class="l{l}" href="#{h}">{html.escape(t)}</a>' for l, t, h in toc if l == 2 or l == 1 and False)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body>
<header class="band"><div class="in"><h1>{html.escape(title)}</h1><p>Architecture documentation · generated {datetime.date.today().isoformat()}</p></div></header>
<div class="wrap"><nav class="toc"><strong>Contents</strong>{nav}</nav><main>
{body}
</main></div>
<footer class="tag">{FOOT}</footer>
<script src="{MERMAID}"></script>
<script>try{{mermaid.initialize({{startOnLoad:true,theme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'default',securityLevel:'strict'}})}}catch(e){{}}</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("--format", required=True, choices=["html", "docx", "pdf"])
    ap.add_argument("--output"); ap.add_argument("--title")
    a = ap.parse_args()
    if not os.path.isfile(a.input): sys.exit(f"error: input not found: {a.input}")
    md = open(a.input, encoding="utf-8").read()
    m = re.search(r"^#\s+(.+)$", md, re.M); title = a.title or (m.group(1).strip() if m else "Architecture Documentation")
    out = a.output or os.path.splitext(a.input)[0] + "." + a.format
    if a.format == "html":
        open(out, "w", encoding="utf-8").write(build_html(md, title))
    else:
        pandoc = shutil.which("pandoc")
        if not pandoc:
            print(f"pandoc not found on PATH; {a.format} export not performed (Argus does not install tools). "
                  "Use another available converter/skill, or export HTML and print/convert it.", file=sys.stderr); sys.exit(3)
        cmd = [pandoc, a.input, "-f", "gfm", "-o", out, "--metadata", f"title={title}"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if r.returncode: print(r.stderr[-500:], file=sys.stderr); sys.exit(r.returncode)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
