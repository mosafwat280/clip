#!/usr/bin/env python3
"""Build /terms and /refund (English and Arabic) from Markdown into the site shell.

    python3 build_legal.py

Sources: legal/<page>.<lang>.md
Outputs: terms/index.html, en/terms/index.html, ar/terms/index.html,
         refund/index.html, en/refund/index.html, ar/refund/index.html

Markdown supported: #..#### headings, paragraphs, bullet and numbered lists,
Markdown tables, **bold**, *italic*, `code`, [text](link), --- rules, and
[Placeholder] which renders as a visible "to fill" badge.
"""
import html
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SUPPORT = "clip.support.eg@gmail.com"
SELLER_EN = "Sphinx Media, based in Egypt"
SELLER_AR = "Sphinx Media، مقرها في مصر"
PHONE = "+20 108 098 5147"
WHATSAPP = "https://wa.me/201080985147"
WA_LABEL = {"en": "WhatsApp", "ar": "واتساب"}

COPY = {
    "en": {
        "dir": "ltr",
        "lang": "en",
        "titles": {"terms": "Terms of Use", "refund": "Refund policy"},
        "nav": [("How it works", "#how"), ("What it does", "#features"),
                ("Price", "#price"), ("FAQ", "#faq")],
        "lang_label": "العربية",
        "footer_tag": "CLIP — Arabic captions, cut on your machine.",
        "footer_links": [("Terms", "terms/"), ("Refund", "refund/")],
        "seller": "Seller: " + SELLER_EN,
        "support_label": "Support: ",
        "back": "Back to the site",
        "other": {"terms": "Refund policy", "refund": "Terms of Use"},
        "skip": "Skip to content",
        "sections": "Sections",
    },
    "ar": {
        "dir": "rtl",
        "lang": "ar",
        "titles": {"terms": "شروط الاستخدام", "refund": "سياسة الاسترجاع"},
        "nav": [("إزاي بتشتغل", "#how"), ("إيه اللي بتعمله", "#features"),
                ("السعر", "#price"), ("أسئلة", "#faq")],
        "lang_label": "English",
        "footer_tag": "CLIP — قص وكابشن عربي على جهازك.",
        "footer_links": [("الشروط", "terms/"), ("الاسترجاع", "refund/")],
        "seller": "البائع: " + SELLER_AR,
        "support_label": "الدعم: ",
        "back": "رجوع للموقع",
        "other": {"terms": "سياسة الاسترجاع", "refund": "شروط الاستخدام"},
        "skip": "تخطَّ إلى المحتوى",
        "sections": "أقسام",
    },
}

# (page, lang, output path) — depth is derived from the output path
PAGES = [
    ("terms", "en", "terms/index.html"),
    ("terms", "en", "en/terms/index.html"),
    ("terms", "ar", "ar/terms/index.html"),
    ("refund", "en", "refund/index.html"),
    ("refund", "en", "en/refund/index.html"),
    ("refund", "ar", "ar/refund/index.html"),
]


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    # [Placeholder] stays visible as a gap to fill, never invented.
    text = re.sub(r"\[([^\]]{1,80})\]", r'<span class="gap">\1</span>', text)
    return text


def table_block(rows):
    head = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    body = []
    for r in rows[2:]:
        body.append([c.strip() for c in r.strip().strip("|").split("|")])
    out = ['<div class="table-wrap"><table>', "<thead><tr>"]
    for c in head:
        out.append("<th>%s</th>" % inline(c))
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>")
        for idx, c in enumerate(r):
            label = head[idx] if idx < len(head) else ""
            out.append('<td data-label="%s">%s</td>' % (html.escape(label, quote=True), inline(c)))
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def to_html(md):
    lines = md.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    list_open = None

    def close_list():
        nonlocal list_open
        if list_open:
            out.append("</%s>" % list_open)
            list_open = None

    while i < len(lines):
        line = lines[i].rstrip()

        if not line.strip():
            close_list()
            i += 1
            continue

        # table: a | ... | line followed by a | --- | separator
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(
                r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            close_list()
            block = [line, lines[i + 1]]
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(table_block(block))
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            close_list()
            level = len(m.group(1))
            # The document title (# ...) becomes the page heading in the shell,
            # so the first h1 is dropped here.
            if level == 1:
                out.append('<p class="doc-title">%s</p>' % inline(m.group(2)))
            else:
                out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,})$", line.strip()):
            close_list()
            out.append("<hr>")
            i += 1
            continue

        m = re.match(r"^\s*([-*]|\d+\.)\s+(.*)$", line)
        if m:
            tag = "ul" if m.group(1) in "-*" else "ol"
            if list_open != tag:
                close_list()
                out.append("<%s>" % tag)
                list_open = tag
            out.append("<li>%s</li>" % inline(m.group(2)))
            i += 1
            continue

        if line.startswith(">"):
            close_list()
            out.append("<blockquote>%s</blockquote>" % inline(line.lstrip("> ").strip()))
            i += 1
            continue

        close_list()
        out.append("<p>%s</p>" % inline(line.strip()))
        i += 1

    close_list()
    return "\n        ".join(out)


def shell(page, lang, body, depth, date):
    c = COPY[lang]
    p = "../" * depth
    title = c["titles"][page]
    other_page = "refund" if page == "terms" else "terms"
    other_lang = "ar" if lang == "en" else "en"
    if lang == "en":
        lang_href = p + "ar/%s/" % page
    else:
        lang_href = p + "en/%s/" % page
    nav = "".join('<a href="%s%s">%s</a>' % (p, h, t) for t, h in c["nav"])
    foot_links = " · ".join('<a href="%s%s">%s</a>' % (p, h, t) for t, h in c["footer_links"])
    return """<!doctype html>
<html lang="{lang}" dir="{dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — CLIP</title>
<meta name="description" content="{title} for CLIP, a Windows app that cuts long video into short clips with Arabic captions.">
<meta name="robots" content="index,follow">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230F0B04'/%3E%3Crect x='11.5' y='11.5' width='9' height='9' transform='rotate(45 16 16)' fill='%23D4AF37'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{p}assets/site.css?v=2">
</head>
<body>
<a class="skip" href="#main">{skip}</a>

<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{p}"><span class="mark" aria-hidden="true"></span>CLIP</a>
    <nav class="nav" aria-label="{sections}">{nav}</nav>
    <a class="lang" href="{lang_href}" hreflang="{other_lang}" lang="{other_lang}">{lang_label}</a>
  </div>
</header>

<main id="main">
  <section class="section legal">
    <div class="wrap">
      <p class="kicker">{title}</p>
      <p class="sub">{seller}<br>{support_label}<a href="mailto:{support}">{support}</a> · <a href="{wa}" target="_blank" rel="noopener"><span dir="ltr">{wa_label} {phone}</span></a>{date_line}</p>
      <article class="prose">
        {body}
      </article>
      <p class="legal-nav"><a href="{p}{other_page}/">{other_title}</a> · <a href="{p}">{back}</a></p>
    </div>
  </section>
</main>

<footer>
  <div class="wrap footer-inner">
    <span>{footer_tag}</span>
    <span><a href="mailto:{support}">{support}</a> · <a href="{wa}" target="_blank" rel="noopener"><span dir="ltr">{wa_label} {phone}</span></a></span>
    <span>{foot_links} · <a href="{lang_href}" hreflang="{other_lang}" lang="{other_lang}">{lang_label}</a> · © 2026</span>
  </div>
</footer>
</body>
</html>
""".format(lang=c["lang"], dir=c["dir"], title=title, p=p, nav=nav,
           skip=c["skip"], sections=c["sections"], lang_href=lang_href,
           other_lang=other_lang, lang_label=c["lang_label"],
           seller=c["seller"], support_label=c["support_label"], support=SUPPORT,
           wa=WHATSAPP, phone=PHONE, wa_label=WA_LABEL[lang],
           date_line=('<br><span class="muted-small">%s</span>' % date) if date else "",
           body=body, other_page=other_page,
           other_title=c["other"][other_page], back=c["back"],
           footer_tag=c["footer_tag"], foot_links=foot_links)


LANDING = [("index.html", "en"), ("en/index.html", "en"), ("ar/index.html", "ar")]


def inject_summaries():
    """Put the condensed summary (legal/summary.<lang>.md) inside the terms
    window on each landing page, between the summary markers."""
    for out, lang in LANDING:
        dst = os.path.join(ROOT, out)
        src = os.path.join(ROOT, "legal", "summary.%s.md" % lang)
        if not (os.path.exists(dst) and os.path.exists(src)):
            print("skip summary (missing file): %s" % out)
            continue
        with open(src, encoding="utf-8") as f:
            body = to_html(f.read())
        with open(dst, encoding="utf-8") as f:
            doc = f.read()
        new, n = re.subn(r"(<!-- summary:start -->).*?(<!-- summary:end -->)",
                         lambda m: m.group(1) + "\n        " + body + "\n        " + m.group(2),
                         doc, flags=re.S)
        if not n:
            print("no summary marker in %s" % out)
            continue
        with open(dst, "w", encoding="utf-8") as f:
            f.write(new)
        print("summary -> %s (%d bytes)" % (out, len(new.encode("utf-8"))))


def main():
    date = os.environ.get("LEGAL_DATE", "")
    for page, lang, out in PAGES:
        src = os.path.join(ROOT, "legal", "%s.%s.md" % (page, lang))
        if not os.path.exists(src):
            print("skip (no source): %s" % src)
            continue
        with open(src, encoding="utf-8") as f:
            md = f.read()
        depth = out.count("/")
        doc = shell(page, lang, to_html(md), depth, date)
        dst = os.path.join(ROOT, out)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(doc)
        print("wrote %s (%d bytes)" % (out, len(doc.encode("utf-8"))))
    inject_summaries()


if __name__ == "__main__":
    main()
