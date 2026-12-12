"""python build.py OUT.html [module ...]   modules: hub run reader (default all)
Inserts parts/<m>.css and parts/<m>.js into base.html slots."""

import pathlib
import sys

here = pathlib.Path(__file__).parent
out = sys.argv[1] if len(sys.argv) > 1 else "out/index.html"
mods = sys.argv[2:] or ["hub", "run", "reader"]
s = (here / "base.html").read_text(encoding="utf-8")
css = ""
js = ""
for m in mods:
    c = here / "parts" / f"{m}.css"
    j = here / "parts" / f"{m}.js"
    if c.exists():
        css += f"/* ── module {m} ── */\n" + c.read_text(encoding="utf-8") + "\n"
    if j.exists():
        js += f"/* ── module {m} ── */\n" + j.read_text(encoding="utf-8") + "\n"
s = s.replace("/* @@AGENT_CSS@@ */", css).replace("/* @@AGENT_JS@@ */", js)
o = here / out
o.parent.mkdir(parents=True, exist_ok=True)
o.write_text(s, encoding="utf-8")
print("wrote", o)
