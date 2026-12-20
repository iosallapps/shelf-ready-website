"""How-to guides at /guides/<slug>/ and /<lang>/guides/<local slug>/, written by build_pages.py.

Sources:
  _tools/guides/i18n/<lang>.json   titles, descriptions, slugs, the words around a guide and, for a
                                   language other than English, the header and footer words ("chrome")
  _tools/guides/<lang>/<slug>.html the body of one guide, named by its English slug

Each guide page is written whole: head, header and footer come from partials.py like every other
page, JSON-LD (Article, HowTo, FAQPage, BreadcrumbList; CollectionPage on an index), hreflang and
campaign links from here. A guide body may use: <p class="guide-answer">, <ol class="guide-steps"
data-howto="name"> with <li><h3>step</h3><p>text</p></li> (a HowTo in JSON-LD), and
<details class="qa-item"><summary>question</summary><p>answer</p></details> (the FAQPage).
Links to /guides/<en-slug>/ are rewritten to the guide in the page's language when it exists.
Every link on a guide page is root-relative, because the page sits two or three folders deep.
"""
import html
import json
import os
import re

import partials

SITE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDES_DIR = os.path.join(SITE_DIR, "_tools", "guides")
GUIDE_DATE = "2026-12-20"
SITE = partials.SITE
APP_STORE = partials.APP_STORE_URL
ORG = {"@type": "Organization", "name": "Visto Apps", "url": "https://vistoapps.com",
       "founder": {"@type": "Person", "name": "Darius Cirjan"}}
APP = {"@type": "MobileApplication", "name": "ShelfReady", "url": SITE + "/",
       "applicationCategory": "PhotographyApplication", "operatingSystem": "iOS 18.0 or later",
       "downloadUrl": APP_STORE, "installUrl": APP_STORE}
# Campaign codes the hand-written pages already use; a guide code may not repeat one.
SITE_CAMPAIGNS = ["home-en", "home-en-hero", "home-en-cta", "support-en", "privacy-en", "terms-en",
                  "privacy-ro", "terms-ro", "404"]
esc = lambda text: html.escape(text, quote=True)


def load_guides():
    folder = os.path.join(GUIDES_DIR, "i18n")
    names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json")) if os.path.isdir(folder) else []
    data = {}
    for lang in ["en"] + [n for n in names if n != "en"]:
        path = os.path.join(folder, f"{lang}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                data[lang] = json.load(handle)
    return data


DATA = load_guides()
ORDER = list(DATA["en"]["guides"]) if "en" in DATA else []
PAGES = {}


def chrome(lang):
    return partials.CHROME_EN if lang == "en" else dict(partials.CHROME_EN, **DATA[lang]["chrome"])


def index_page(lang):
    return ("" if lang == "en" else f"{lang}/") + "guides/index.html"


def guide_page(slug, lang):
    meta = DATA.get(lang, {}).get("guides", {}).get(slug)
    if not meta or not os.path.exists(os.path.join(GUIDES_DIR, lang, f"{slug}.html")):
        return None
    return ("" if lang == "en" else f"{lang}/") + f"guides/{meta['slug']}/index.html"


def slugs(lang):
    return [s for s in ORDER if guide_page(s, lang)]


def langs():
    """English first, then every language with at least one written guide."""
    return [lang for lang in DATA if lang == "en" or slugs(lang)]


def register():
    index_alts = {lang: index_page(lang) for lang in langs()}
    for lang in langs():
        data = DATA[lang]
        PAGES[index_page(lang)] = {
            "path": "/" + index_page(lang).removesuffix("index.html"), "lang": lang, "kind": "guides",
            "title": data["index"]["title"], "description": data["index"]["description"],
            "crumb": data["ui"]["crumb_guides"], "alts": index_alts, "campaign": f"guides-{lang}",
        }
    for slug in ORDER:
        alts = {lang: guide_page(slug, lang) for lang in langs() if guide_page(slug, lang)}
        short = DATA["en"]["guides"][slug]["ct"]
        for lang, page in alts.items():
            g = DATA[lang]["guides"][slug]
            PAGES[page] = {
                "path": "/" + page.removesuffix("index.html"), "lang": lang, "kind": "guide", "slug": slug,
                "title": g["title"], "description": g["description"], "crumb": g["h1"], "alts": alts,
                "campaign": f"guide-{short}-{lang}",
            }
    codes = [c for info in PAGES.values() for c in (info["campaign"], info["campaign"] + "-cta")] + SITE_CAMPAIGNS
    assert len(codes) == len(set(codes)), "campaign codes repeat"
    assert all(len(c) <= partials.CAMPAIGN_MAX for c in codes), "campaign code too long"


register()


def url(page):
    return SITE + PAGES[page]["path"]


def hreflang_pairs(page):
    alts = PAGES[page]["alts"]
    return [(lang, url(p)) for lang, p in alts.items()] + [("x-default", url(alts.get("en", page)))]


def ui(lang):
    return DATA[lang]["ui"]


ARROW = ('<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">'
         '<path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.6" '
         'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def cards(lang, items, level, pad=16):
    data = DATA[lang]
    out = []
    for slug in items:
        g = data["guides"][slug]
        out.append(f'<a class="guide-card" href="{PAGES[guide_page(slug, lang)]["path"]}">'
                   f'<{level}>{esc(g["h1"])}</{level}><p>{esc(g["card"])}</p>'
                   f'<span class="guide-more" aria-hidden="true">{esc(data["ui"]["read"])}{ARROW}</span></a>')
    inner = "\n".join(" " * (pad + 4) + c for c in out)
    return f'<div class="guide-cards">\n{inner}\n{" " * pad}</div>'


def teaser(lang="en"):
    """The guides block on the English home page."""
    u = ui(lang)
    return (
        '<section class="section guides-teaser" id="guides" aria-labelledby="guides-title">\n'
        '            <div class="wrap">\n'
        f'                <h2 class="section-title" id="guides-title">{u["teaser_h2"]}</h2>\n'
        f'                <p class="section-intro">{esc(u["teaser_lede"])}</p>\n'
        f'                {cards(lang, slugs(lang), "h3")}\n'
        f'                <p class="guides-all"><a href="{PAGES[index_page(lang)]["path"]}">{esc(u["teaser_all"])}</a></p>\n'
        '            </div>\n'
        '        </section>'
    )


def localize_links(body, lang):
    def fix(match):
        page = guide_page(match.group(1), lang)
        return f'href="{PAGES[page]["path"]}{match.group(2) or ""}"' if page else match.group(0)
    return re.sub(r'href="/guides/([a-z0-9-]+)/(#[^"]*)?"', fix, body)


def expand_faq(body):
    """<details class="qa-item"><summary>Q</summary><p>A</p></details> into the support page's
    FAQ markup, so a guide FAQ looks like the one on support.html."""
    body = body.replace('<div class="qa">', '<div class="faq">')
    return re.sub(r'<details class="qa-item">\s*<summary>(.*?)</summary>\s*(<p>.*?</p>)\s*</details>',
                  lambda m: ('<details class="qa-item">\n'
                             f'                        <summary>{m.group(1).strip()}</summary>\n'
                             f'                        <div class="answer">{m.group(2)}</div>\n'
                             '                    </details>'), body, flags=re.S)


def lang_list(page):
    info = PAGES[page]
    u = ui(info["lang"])
    items = [f'<li><a href="{PAGES[p]["path"]}" hreflang="{code}" lang="{code}">{esc(DATA[code]["ui"]["lang_self"])}</a></li>'
             for code, p in info["alts"].items() if code != info["lang"]]
    if not items:
        return ""
    return (f'<nav class="guide-langs" aria-label="{esc(u["langs_aria"])}"><span>{esc(u["langs_label"])}</span>'
            f'<ul>{"".join(items)}</ul></nav>')


def crumbs(page):
    info = PAGES[page]
    items = [("ShelfReady", "/")]
    if info["kind"] == "guide":
        items.append((ui(info["lang"])["crumb_guides"], PAGES[index_page(info["lang"])]["path"]))
    return items + [(info["crumb"], info["path"])]


def cta(page):
    info = PAGES[page]
    u = ui(info["lang"])
    return (
        '            <section class="guide-cta" aria-labelledby="guide-cta-title">\n'
        f'                <h2 id="guide-cta-title">{u["cta_h2"]}</h2>\n'
        f'                <p>{esc(u["cta_lede"])}</p>\n'
        f'                <a class="badge-link" href="{esc(partials.campaign_link(info["campaign"] + "-cta"))}"><img src="/img/app-store-black-en-us.svg" width="156" height="52" alt="{esc(u["badge_alt"])}" loading="lazy"></a>\n'
        f'                <p class="guide-cta-note">{esc(u["cta_req"])}</p>\n'
        '            </section>\n'
    )


def body_source(info):
    with open(os.path.join(GUIDES_DIR, info["lang"], f"{info['slug']}.html"), encoding="utf-8") as handle:
        return handle.read().strip()


def article(page):
    info = PAGES[page]
    lang = info["lang"]
    u = ui(lang)
    trail = crumbs(page)
    crumb_html = "".join(
        f'<li><a href="{href}">{esc(name)}</a></li>' if i < len(trail) - 1 else f'<li aria-current="page">{esc(name)}</li>'
        for i, (name, href) in enumerate(trail))
    out = f'            <nav class="crumbs" aria-label="{esc(u["crumb_aria"])}"><ol>{crumb_html}</ol></nav>\n'
    if info["kind"] == "guides":
        data = DATA[lang]["index"]
        return (out +
                '            <div class="guide-head">\n'
                f'                <h1>{esc(data["h1"])}</h1>\n'
                f'                <p class="lede">{esc(data["lede"])}</p>\n'
                f'                {lang_list(page)}\n'
                '            </div>\n'
                f'            {cards(lang, slugs(lang), "h2", 12)}\n'
                + cta(page))
    g = DATA[lang]["guides"][info["slug"]]
    body = expand_faq(localize_links(body_source(info), lang))
    others = [s for s in slugs(lang) if s != info["slug"]]
    related = ""
    if others:
        related = ('            <section class="guide-related" aria-labelledby="guide-more-title">\n'
                   f'                <h2 id="guide-more-title">{esc(u["more"])}</h2>\n'
                   f'                {cards(lang, others, "h3")}\n'
                   '            </section>\n')
    return (out +
            '            <div class="guide-head">\n'
            f'                <h1>{esc(g["h1"])}</h1>\n'
            f'                <p class="guide-date">{esc(u["updated"])} <time datetime="{GUIDE_DATE}">{esc(u["date"])}</time></p>\n'
            f'                {lang_list(page)}\n'
            '            </div>\n'
            '            <div class="guide-body">\n'
            f'            {body}\n'
            '            </div>\n'
            + cta(page) + related)


def plain(markup):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def jsonld(page):
    info = PAGES[page]
    lang = info["lang"]
    here = url(page)
    trail = [{"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + href}
             for i, (name, href) in enumerate(crumbs(page))]
    graph = []
    if info["kind"] == "guides":
        graph.append({
            "@type": "CollectionPage", "@id": here + "#page", "url": here, "name": info["title"],
            "description": info["description"], "inLanguage": lang, "publisher": ORG,
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": url(guide_page(s, lang)),
                 "name": DATA[lang]["guides"][s]["h1"]} for i, s in enumerate(slugs(lang))]},
        })
    else:
        markup = body_source(info)
        graph.append({
            "@type": "Article", "@id": here + "#article", "headline": info["crumb"],
            "description": info["description"], "inLanguage": lang, "datePublished": GUIDE_DATE,
            "dateModified": GUIDE_DATE, "mainEntityOfPage": here, "image": SITE + "/og-image.png",
            "author": ORG, "publisher": ORG, "about": APP,
        })
        for name, steps in re.findall(r'<ol class="guide-steps" data-howto="([^"]+)">(.*?)</ol>', markup, re.S):
            items = []
            for i, li in enumerate(re.findall(r"<li>(.*?)</li>", steps, re.S), 1):
                title = re.search(r"<h3>(.*?)</h3>", li, re.S)
                items.append({"@type": "HowToStep", "position": i, "name": plain(title.group(1)),
                              "text": plain(re.sub(r"<h3>.*?</h3>", "", li, flags=re.S))})
            graph.append({"@type": "HowTo", "name": html.unescape(name), "inLanguage": lang, "step": items})
        faq = [{"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
               for q, a in re.findall(r'<details class="qa-item">\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>\s*</details>', markup, re.S)]
        if faq:
            graph.append({"@type": "FAQPage", "@id": here + "#faq", "inLanguage": lang, "mainEntity": faq})
    graph.append({"@type": "BreadcrumbList", "itemListElement": trail})
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)
    return '<script type="application/ld+json">\n' + body.replace("</", "<\\/") + "\n    </script>"


def root_relative(markup):
    """Same rule as the 404 page: a page below the root needs every local link from the root."""
    return re.sub(r'(href|src)="(?!https?:|mailto:|#|/)(\./)?', r'\1="/', markup)


def render(page):
    info = PAGES[page]
    lang = info["lang"]
    words = chrome(lang)
    guides_href = PAGES[index_page(lang)]["path"]
    path = info["path"].lstrip("/")
    alternates = hreflang_pairs(page)
    head = partials.head(info["title"], info["description"], path, locale=words["locale"],
                         og_type="article" if info["kind"] == "guide" else "website")
    # partials.head writes the canonical; the hreflang cluster follows it.
    links = "".join(f'\n    <link rel="alternate" hreflang="{code}" href="{href}">' for code, href in alternates)
    head = re.sub(r'(<link rel="canonical" href="[^"]+">)', lambda m: m.group(1) + links, head, count=1)
    current = guides_href.lstrip("/") if info["kind"] == "guides" else ""
    header = partials.header(current, path, words=words, campaign=info["campaign"], guides_href=guides_href.lstrip("/"))
    footer = partials.footer(path, words=words, campaign=info["campaign"], guides_href=guides_href.lstrip("/"))
    doc = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    {head}
    {jsonld(page)}
</head>
<body>
    <div class="animated-bg" aria-hidden="true"></div>
    <a class="skip-link" href="#main">{esc(ui(lang)["skip"])}</a>
    {header}

    <main id="main" class="guide-main">
        <article class="wrap guide">
{article(page)}        </article>
    </main>

    {footer}
    <script src="script.js?v=20261116s" defer></script>
</body>
</html>
"""
    return root_relative(doc)


def write_all():
    for page in PAGES:
        target = os.path.join(SITE_DIR, page)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(render(page))
        print("generated", page)


def sitemap_rows():
    rows = []
    for page in PAGES:
        links = "".join(f'\n        <xhtml:link rel="alternate" hreflang="{code}" href="{href}"/>'
                        for code, href in hreflang_pairs(page))
        rows.append(f'    <url><loc>{url(page)}</loc><lastmod>{GUIDE_DATE}</lastmod>{links}\n    </url>')
    return rows


def write_llms():
    """The Guides block of llms.txt, rewritten from the guide list on every build."""
    path = os.path.join(SITE_DIR, "llms.txt")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = re.sub(r"\n## Guides\n.*?(?=\n## |\Z)", "", text, flags=re.S).rstrip("\n") + "\n"
    lines = ["## Guides", "", f"- [{DATA['en']['index']['h1']}]({url(index_page('en'))})"]
    lines += [f"- [{DATA['en']['guides'][s]['h1']}]({url(guide_page(s, 'en'))})" for s in slugs("en")]
    for lang in langs()[1:]:
        lines.append(f"- [{DATA[lang]['index']['h1']} ({DATA[lang]['ui']['lang_self']})]({url(index_page(lang))})")
        lines += [f"  - [{DATA[lang]['guides'][s]['h1']}]({url(guide_page(s, lang))})" for s in slugs(lang)]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text + "\n" + "\n".join(lines) + "\n")
