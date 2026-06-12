# -*- coding: utf-8 -*-
"""Sanity-check the generated docs/ site: assets exist, no template leaks."""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
DOCS = "docs"
problems = []
for page_name in ["index.html", "results.html", "concepts.html"]:
    html = open(os.path.join(DOCS, page_name), encoding="utf-8").read()
    for src in re.findall(r'src="([^"]+)"', html):
        if not src.startswith(("http", "data:")) and \
                not os.path.exists(os.path.join(DOCS, src)):
            problems.append((page_name, src))
    for href in re.findall(r'href="((?:downloads|assets)/[^"]+)"', html):
        if not os.path.exists(os.path.join(DOCS, href)):
            problems.append((page_name, href))
    leaks = re.findall(r"\{[a-z_]+\}", html)
    if leaks:
        problems.append((page_name, "TEMPLATE LEAKS: " + str(set(leaks))))

print("problems:", problems if problems else "NONE")
print("charts:", len(os.listdir(os.path.join(DOCS, "assets", "charts"))))
print("downloads:", os.listdir(os.path.join(DOCS, "downloads")))
nb = open(os.path.join(DOCS, "notebook.html"), encoding="utf-8").read()
print("notebook rtl css injected:", "jp-RenderedMarkdown" in nb and "Tajawal" in nb)
print("notebook size MB:", round(len(nb) / 1e6, 2))
