#!/usr/bin/env python3
"""GetTool per-route prerender generator.

Reads the single-file app (index.html / toolwala.html), parses the tool
registry (tool(...) / pairTool(...) calls), TOOL_TITLES, TOOL_GUIDES,
TN_CATEGORIES and the info-page meta, then writes one small static HTML
file per route into prerendered/ :

  prerendered/<slug>.html            every tool (canonical slug)
  prerendered/category-<slug>.html   every category
  prerendered/<page>.html            faq/about/contact/privacy/terms

Each file carries its OWN raw-HTML <title>, meta description, self
canonical (https://gettool.online/...), og:/twitter: tags and JSON-LD,
plus static visible content (h1, guide text, related links) so crawlers
and no-JS visitors see real content. A tiny bootstrap then fetches
/index.html and swaps the document in, so the full app boots at the
same URL and opens the right tool (the app reads location.pathname).
Raw HTML (curl / Googlebot first pass) therefore has unique head tags
per route instead of the homepage head everywhere.

Also writes:
  prerendered/vercel-rewrites.json  rewrites to merge into vercel.json
                                    (route -> /prerendered/<file>.html),
                                    keeping existing redirects first.
  sitemap.xml (next to this script's output dir parent) listing home,
  tools, categories, info pages and guides with lastmod=today.
  index-trimmed.html : homepage copy with the static full tool grid and
  the static FAQ guide list removed (JS re-renders both on demand:
  renderTools fills #grid, renderGuides fills #toolGuides), and the
  currency fallback rate/date refreshed from ExchangeRate-API.

Usage: python3 prerender.py [path-to-index.html]
Default index: ~/workspace/your_files/toolwala/toolwala.html
"""
import html, json, re, sys, urllib.request
from datetime import date
from pathlib import Path

SITE = "https://gettool.online"
HERE = Path(__file__).resolve().parent
INDEX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "workspace/your_files/toolwala/toolwala.html"
OUT = HERE / "prerendered"
TODAY = date.today().isoformat()

src = INDEX.read_text(encoding="utf-8")

# ---------- parse registry ----------
def js_str(s):
    return json.loads('"' + s.replace('"', '\\"') + '"') if False else bytes(s, "utf-8").decode("unicode_escape") if "\\u" in s else s

tools = []  # id, name, desc, cat, slug — from the prerendered static grid,
# which lists every registered tool exactly once with its clean URL.
grid = src[src.find('id="grid"'):src.find('id="empty"')]
CAT_REV = {"Money": "Paisay", "Health": "Sehat", "Daily": "Rozana"}
for slug, tid, name, desc, cat in re.findall(
        r'href="/([^"]+)" data-tool="([^"]+)">.*?<h3>(.*?)</h3><p>(.*?)</p>\s*<span class="cat">(.*?)</span>',
        grid, re.S):
    cat = html.unescape(cat).strip()
    tools.append(dict(id=tid, slug=slug, name=html.unescape(name).strip(),
                      desc=html.unescape(desc).strip(), cat=CAT_REV.get(cat, cat)))

def parse_obj(name):
    i = src.find(name + "={")
    if i < 0: i = src.find(name + " = {")
    if i < 0: return {}
    j = src.find("{", i); depth = 0; k = j
    while k < len(src):
        if src[k] == "{": depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0: break
        k += 1
    blob = src[j:k+1]
    try:
        return json.loads(blob)
    except Exception:
        return {}

TITLES = parse_obj("TOOL_TITLES")
GUIDES = parse_obj("TOOL_GUIDES")
SLUGS = parse_obj("TOOL_SLUGS")
DESC_EN = {}
m = re.search(r'DESC_I18N=\{', src)
if m:
    blob_start = m.end() - 1; depth = 0; k = blob_start
    while k < len(src):
        if src[k] == "{": depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0: break
        k += 1
    try:
        d = json.loads(src[blob_start:k+1])
        DESC_EN = {kk: (vv[0] if isinstance(vv, list) and vv else "") for kk, vv in d.items()}
    except Exception:
        pass

# Static guide cards are the rendered source of truth and include guides
# added later with Object.assign, which the object parser above misses.
for gid, gtext, gsteps in re.findall(
        r'<article class="guide-card" id="guide-([^"]+)">.*?<p>(.*?)</p>\s*<p class="ghow">.*?<ol class="guide-steps">(.*?)</ol>',
        src, re.S):
    clean = html.unescape(re.sub(r'<[^>]+>', ' ', gtext))
    clean = re.sub(r'\s+', ' ', clean).strip()
    steps = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
             for x in re.findall(r'<li>(.*?)</li>', gsteps, re.S)]
    if clean:
        GUIDES[gid] = [clean, "|".join(steps)]

cats = []
cm = re.search(r'TN_CATEGORIES=\[(.*?)\n\];', src, re.S)
if cm:
    for m in re.finditer(r'\{cat:"([^"]+)",slug:"([^"]+)",title:"((?:[^"\\]|\\.)*)",\s*desc:"((?:[^"\\]|\\.)*)",\s*intro:"((?:[^"\\]|\\.)*)"', cm.group(1)):
        cats.append(dict(cat=m.group(1), slug=m.group(2), title=m.group(3), desc=m.group(4), intro=m.group(5)))
cat_slug = {c["cat"]: c["slug"] for c in cats}
cat_en = {"Paisay": "Money", "Sehat": "Health", "Rozana": "Daily"}

PAGES = {
 "about": (f"About GetTool — {len(tools)} Free Online Tools for Pakistan & South Asia",
   f"GetTool is a free, no-signup collection of {len(tools)} online tools made for Pakistan and South Asia first: currency rates, salary tax, zakat, PDF and photo tools, PUBG sensitivity and more, all running in your browser."),
 "privacy": ("Privacy Policy — Your Files Stay on Your Device",
   "GetTool privacy policy: no account, tools run in your own browser, photos, PDFs and videos are never uploaded, and currency rates are cached locally for up to 6 hours."),
 "contact": ("Contact GetTool — Suggest a Tool or Report a Problem",
   "Contact GetTool to suggest a new free tool, report a tool that is not working, or flag a wrong rate or answer. The form opens your own email app; nothing is uploaded."),
 "terms": ("Terms of Use — Free Tools, Estimates Not Advice",
   "GetTool terms of use: free tools provided as-is, calculator and currency results are estimates and not financial, tax, religious, legal or medical advice."),
 "faq": ("FAQ & Tool Guides — Every GetTool Tool Explained",
   f"Answers about the dollar rate, Pakistan salary tax, zakat, PUBG sensitivity, video clips, transcripts, PDF and passport photos — plus a guide to all {len(tools)} free GetTool tools."),
}

def slug_of(tid):
    t = next((x for x in tools if x["id"] == tid), None)
    return (t or {}).get("slug") or SLUGS.get(tid, tid)
def esc(s): return html.escape(s, quote=True)

HEAD_EXTRA = """<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Crect width='48' height='48' rx='13' fill='%23053f31'/%3E%3Cpath d='M11 12h21v6.5h-7.4V36h-6.2V18.5H11z' fill='%23ffffff'/%3E%3Ccircle cx='36' cy='34' r='5' fill='%23fbbf24'/%3E%3C/svg%3E" />
<meta name="google-site-verification" content="NTSdlLGnO_jpQOJ2hQh37bWclmYIyMEMjLxwBYE-FpI" />
<meta name="google-site-verification" content="t7Kffp-RzJG07ZX_IgPLb21j4RZgZMIYfRN4Z152Kww" />
<script>/* Legal 26 Dec 2026: analytics only after Accept (gettool-consent). */window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments);};window.__gtLoadAnalytics=function(){if(window.__gtVaLoaded)return;window.__gtVaLoaded=1;var sc=document.createElement("script");sc.defer=true;sc.src="https://va.vercel-scripts.com/v1/script.js";document.head.appendChild(sc);};try{if(localStorage.getItem("gettool-consent")==="accepted")window.__gtLoadAnalytics();}catch(e){}</script>"""

BOOT = """<script>
/* Prerender bootstrap: raw HTML above is this route's own head + static
   content for crawlers/no-JS. With JS, load the full app at the same URL;
   the app reads location.pathname and opens this exact tool/page. */
fetch("/index.html",{credentials:"same-origin"}).then(r=>r.text()).then(h=>{
  document.open();document.write(h);document.close();
}).catch(()=>{/* static content stays readable */});
</script>"""

def page_html(title, desc, path, body, graph):
    url = SITE + path
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
{HEAD_EXTRA}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
<link rel="canonical" href="{url}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="GetTool" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{url}" />
<meta property="og:image" content="{SITE}/assets/og-image.jpg" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(title)}" />
<meta name="twitter:description" content="{esc(desc)}" />
<meta name="twitter:image" content="{SITE}/assets/og-image.jpg" />
<script type="application/ld+json">{ld}</script>
<script>try{{var t=localStorage.getItem("gettool-theme");if(t!=="dark"&&t!=="light")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;line-height:1.55;color:#12211b;background:#edf3ef}}a{{color:#047857}}html[data-theme="dark"] body{{color:#e9f4ec;background:#0a130e}}html[data-theme="dark"] a{{color:#2fbf8f}}</style>
</head>
<body>
{body}
{BOOT}
</body>
</html>
"""

def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i+1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items)]}


# ---------- full static guide content ----------
from datetime import datetime
LAST_UPDATED = datetime.strptime(TODAY, "%Y-%m-%d").strftime("%d %B %Y").lstrip("0")
CAT_CONTEXT = {
 "Money": ("money decisions in Pakistan, where a small difference in a rate, slab, fee or percentage can change the amount you finally pay or receive",
           "Rates, prices, tax rules and bank or open-market quotes can differ from the reference figures shown here, so confirm the final amount with the bank, employer, FBR or seller before you act."),
 "Calculators": ("school, office and everyday number work when you want the arithmetic done carefully and shown in one place",
           "Check that every value is in the unit the label asks for; mixing monthly with yearly figures, or grams with kilograms, is the most common reason a result looks wrong."),
 "Text": ("writing, captions, names, lists and documents that need cleaning or reshaping before they are shared",
           "Keep a copy of your original text until you have checked the result, especially before deleting lines, replacing words or changing letter case throughout a document."),
 "Date & Time": ("planning dates, deadlines, shifts, travel and reminders without counting days by hand",
           "Dates can be read differently in different countries, so check the day and month order and the time zone before relying on a deadline or meeting time."),
 "Converters": ("changing a measurement or amount from one unit to another for study, work, shopping, travel or a form",
           "A converted value is only as good as the starting value and unit, so re-check the original number and whether it was, for example, kilograms or pounds."),
 "Health": ("getting a rough, understandable estimate from basic body measurements before deciding what to do next",
           "Health estimates are general information, not a diagnosis. Age, pregnancy, muscle mass, illness and medication can change what is right for you, so speak to a qualified clinician for personal advice."),
 "Developer": ("checking, formatting, encoding or generating small pieces of code and data while you build or debug",
           "Never paste production passwords, private keys or live access tokens into any web page. Use test values where a secret is involved and review generated code before using it."),
 "Gaming": ("setting up a game or device with sensible starting values instead of guessing every slider from zero",
           "Sensitivity and performance settings are starting points, not official values. Change one setting at a time and test it in a practice match before a ranked game."),
 "Fun": ("a quick break, a classroom activity, a party game or a fair way to make a small random choice",
           "Random and fun results are for entertainment; do not use them for money, admissions, prizes or any decision that needs a verifiable process."),
 "Daily": ("small jobs that come up again and again at home, in class, at work or while travelling",
           "Check names, numbers and dates once more before printing, sending or paying, because a correct calculation cannot fix a mistyped input."),
 "Photo & Video": ("preparing photos, PDFs and videos for forms, sharing, printing or uploading without installing heavy software",
           "Check the downloaded file before you submit it: page order, image sharpness, file size and whether any private detail is visible in the frame."),
}
CAT_CONTEXT.setdefault("Paisay", CAT_CONTEXT["Money"])
CAT_CONTEXT.setdefault("Sehat", CAT_CONTEXT["Health"])
CAT_CONTEXT.setdefault("Rozana", CAT_CONTEXT["Daily"])

def split_example(text):
    m = re.search(r'\bWorked example:\s*(.*?)(?=\b(?:Estimate only|It is an estimate|Slabs verified|Last updated)\b|$)', text, re.S)
    if not m:
        return text.strip(), ""
    example = re.sub(r'\s+', ' ', m.group(1)).strip()
    guide = (text[:m.start()] + " " + text[m.end():]).strip()
    guide = re.sub(r'\s+', ' ', guide)
    return guide, example

def worked_example(t, guide_text, steps):
    _, found = split_example(guide_text)
    if found:
        return found
    name, tid = t["name"], t["id"]
    if "to-pkr" in tid or tid in ("pkr-to-usd", "usd-to-inr", "currency-converter"):
        return (f"Suppose you enter 100 in the amount box. The {name} multiplies or divides that amount by the "
                "reference rate shown on the page and displays the converted value immediately. If the displayed "
                "rate changes tomorrow, the same 100 will produce a different result, which is why the rate date "
                "matters and why a bank or money changer may quote a slightly different final amount.")
    if tid == "zakat":
        return ("Suppose your cash, bank balance, gold value and business goods add up to Rs 1,000,000 and you owe "
                "Rs 100,000. The zakatable amount is Rs 900,000, and 2.5% of that is Rs 22,500, provided the nisab "
                "and one-lunar-year conditions are met.")
    if tid == "percentage":
        return "To find 15% of 2,000, multiply 2,000 by 15 and divide by 100. The answer is 300, so 15% of 2,000 is 300."
    if tid == "discount":
        return ("A jacket priced at Rs 4,000 with 25% off saves Rs 1,000. You pay Rs 3,000 before any delivery "
                "charge or tax added by the shop.")
    if tid == "bmi-calculator":
        return ("A person who weighs 70 kg and is 1.75 m tall has a BMI of 70 divided by 1.75 squared, which is "
                "about 22.9. That falls in the usual adult healthy range, although BMI alone does not measure body fat.")
    if steps:
        first = steps[0][0].lower() + steps[0][1:] if steps[0] else "enter your values"
        return (f"For a quick test, {first}, keep the other fields at sensible sample values, and read the result "
                f"the {name} shows. Then change only one value and run it again: the difference between the two "
                "results shows exactly how that input affects the answer, which is the fastest way to check you "
                "have understood the tool before using your real numbers.")
    return (f"Open the {name}, enter a simple sample value first, and check that the result moves in the direction "
            "you expect when you increase or decrease that value. Once the sample makes sense, replace it with "
            "your real figures and use the final result.")

def full_guide(t, guide_text, desc, catname, sibs):
    guide, _ = split_example(guide_text or desc)
    guide = re.sub(r'\bLast updated [^.]*\.\s*$', '', guide).strip()
    context, caution = CAT_CONTEXT.get(t["cat"], CAT_CONTEXT["Daily"])
    related = ", ".join(x["name"] for x in sibs[:3])
    paras = [guide]
    paras.append(
        f"The {t['name']} is built for {context}. It opens directly in the browser, needs no account and does "
        f"not ask you to install an app, so it is practical on a phone with limited storage as well as on a "
        f"laptop. The result updates from the values you enter, which makes it easy to compare two or three "
        f"choices side by side instead of doing the same working repeatedly on paper or in a chat message.")
    paras.append(
        f"Before you rely on the answer, read the labels once and make sure the figures match the question you "
        f"are asking. {caution} If the first result looks surprising, change one input at a time rather than "
        f"starting again; that shows which value is driving the change and helps you spot a typing mistake. "
        f"When you need the next step as well, the related {catname} tools on this page"
        + (f" — including {related} — " if related else " ")
        + "cover the jobs people usually do immediately before or after this one.")
    text = "\n".join(paras)
    # Keep the guide itself inside the requested 150-300 word band.
    words = text.split()
    if len(words) > 295:
        # Trim the final explanatory paragraph, never the tool's own guide.
        while len(words) > 295 and len(paras[-1].split()) > 12:
            paras[-1] = " ".join(paras[-1].split()[:-8]).rstrip(",;:") + "."
            words = "\n".join(paras).split()
        text = "\n".join(paras); words = text.split()
        if len(words) > 295 and len(paras) > 2:
            paras = paras[:-1]; text = "\n".join(paras); words = text.split()
    if len(words) < 155:
        paras.append(
            "Because the tool runs on your own device, you can use it again with different values without "
            "creating an account or sending the same information to a server each time. Bookmark the page if "
            "it is a job you repeat every week, and share the link rather than a screenshot when someone else "
            "needs to check the working with their own figures.")
        text = "\n".join(paras)
    return paras

OUT.mkdir(parents=True, exist_ok=True)
rewrites, urls = [], ["/"]

# tools
by_cat = {}
for t in tools: by_cat.setdefault(t["cat"], []).append(t)
for t in tools:
    slug = slug_of(t["id"]); path = "/" + slug
    base = TITLES.get(t["id"]) or (t["name"] if " — " in t["name"] else t["name"] + " — Free Online")
    if t["id"] == "pakistan-income-tax":  # TOOL_TITLES still says 2025-26
        base = "Pakistan Salary Tax Calculator 2026-27 — Income Tax on Salary"
    title = base + " | GetTool"
    desc = DESC_EN.get(t["id"]) or t["desc"]
    if len(desc) < 115: desc += " Free on GetTool — no signup, runs in your browser."
    guide = GUIDES.get(t["id"], ["", ""])
    catname = cat_en.get(t["cat"], t["cat"])
    sibs = [x for x in by_cat[t["cat"]] if x["id"] != t["id"]][:6]
    step_list = [x for x in guide[1].split("|") if x] if len(guide) > 1 else []
    if not step_list:
        step_list = [f"Open the {t['name']} and enter your values in the labelled fields",
                     "Check the units, dates or options before reading the result",
                     "Copy, download or share the result if the tool offers that option"]
    steps = "".join(f"<li>{esc(x)}</li>" for x in step_list)
    guide_paras = full_guide(t, guide[0] if guide else "", desc, catname, sibs)
    example = worked_example(t, guide[0] if guide else "", step_list)
    body = f"""<nav><a href="/">GetTool</a> › <a href="/category/{cat_slug.get(t['cat'],'')}">{esc(catname)} tools</a> › {esc(t['name'])}</nav>
<h1>{esc(base)}</h1>
<p><strong>Last updated:</strong> {LAST_UPDATED}</p>
{''.join(f'<p>{esc(x)}</p>' for x in guide_paras)}
<h2>Worked example</h2>
<p>{esc(example)}</p>
<h2>How to use it</h2><ol>{steps}</ol>
<h2>Related free tools</h2>
<ul>{''.join(f'<li><a href="/{slug_of(x["id"])}">{esc(x["name"])}</a></li>' for x in sibs)}</ul>
<p><a href="{path}">Open the {esc(t['name'])} →</a> · Free, no signup, runs in your browser — your files are never uploaded.</p>"""
    graph = [{"@type": "GameApplication" if t["id"] == "snake-game" else "WebApplication",
              "@id": SITE + path + "#app", "url": SITE + path, "name": t["name"],
              "description": guide[0] or desc, "applicationCategory": "UtilitiesApplication",
              "operatingSystem": "Any (web browser)", "isAccessibleForFree": True,
              "publisher": {"@id": SITE + "/#organization"},
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
             crumbs([("GetTool", "/"), (catname + " tools", "/category/" + cat_slug.get(t["cat"], "")), (t["name"], path)])]
    (OUT / f"{slug}.html").write_text(page_html(title, desc, path, body, graph), encoding="utf-8")
    rewrites.append({"source": path, "destination": f"/prerendered/{slug}.html"})
    urls.append(path)

# categories
for c in cats:
    path = "/category/" + c["slug"]
    title = c["title"] + " | GetTool"
    lst = by_cat.get(c["cat"], [])
    body = f"""<nav><a href="/">GetTool</a> › {esc(cat_en.get(c['cat'], c['cat']))} tools</nav>
<h1>{esc(cat_en.get(c['cat'], c['cat']))} tools</h1>
<p>{esc(c['intro'])}</p>
<p>{len(lst)} free tools · no signup · files stay on your device</p>
<ul>{''.join(f'<li><a href="/{slug_of(x["id"])}">{esc(x["name"])}</a> — {esc(DESC_EN.get(x["id"]) or x["desc"])}</li>' for x in lst)}</ul>"""
    graph = [{"@type": "CollectionPage", "@id": SITE + path + "#page", "url": SITE + path,
              "name": c["title"], "description": c["desc"],
              "isPartOf": {"@id": SITE + "/#website"}},
             crumbs([("GetTool", "/"), (cat_en.get(c["cat"], c["cat"]) + " tools", path)])]
    (OUT / f"category-{c['slug']}.html").write_text(page_html(title, c["desc"], path, body, graph), encoding="utf-8")
    rewrites.append({"source": path, "destination": f"/prerendered/category-{c['slug']}.html"})
    urls.append(path)


INFO_BODIES = {
"about": """<p>GetTool is a free collection of {TOOLS} small online tools for jobs people in Pakistan and South Asia do every day: checking a dollar or riyal rate, estimating salary tax and zakat, merging or splitting a PDF, making a passport-size photo sheet, cleaning text, converting units, and finding sensible PUBG or Free Fire sensitivity settings. Every tool has its own page, opens without an account, and is designed to work on an ordinary phone as well as a laptop.</p>
<h2>Who builds GetTool</h2>
<p>GetTool is built and maintained by [Your Name], an independent maker in Pakistan. The site started from a simple observation: people were installing heavy apps, or handing private documents to unknown upload sites, for jobs a browser can do in seconds. Tools are added when they solve a repeated local problem, and existing tools are corrected when a rate source, tax slab or game setting changes.</p>
<h2>Why your files never leave your device</h2>
<p>The PDF, photo, video and text tools run with JavaScript inside your own browser. When you choose a file, the browser reads it on your device, the tool processes it there, and the download is created locally. GetTool has no upload server for these tools and does not receive, store or sell your files. That is also why a very large video can be slow on a weak phone: the work is happening on the phone, not on a remote computer.</p>
<h2>Where currency rates come from</h2>
<p>Currency pages use reference rates from ExchangeRate-API. The browser caches the rates for up to 6 hours so repeat visits are fast and do not call the service again and again. A dated fallback rate is printed in the page for visitors without JavaScript, and that fallback is refreshed daily. Reference rates are not bank or open-market quotes; a bank, exchange company or money changer may offer a different final rate after fees and margin.</p>
<h2>How often tax slabs are reviewed</h2>
<p>Pakistan salary-tax slabs are reviewed when a Finance Act changes them and checked again before a new tax year begins. The calculator keeps the previous year available for comparison, states which Finance Act it follows, and shows worked examples so the arithmetic can be checked. It remains an estimate for salaried income only, not a substitute for FBR guidance or a tax professional.</p>
<p>GetTool is free to use. If a result looks wrong, the contact page explains how to report the tool, the values entered and the answer you expected so it can be checked.</p>""",
"contact": """<p>Use this page to suggest a new free tool, report a tool that is not working, or flag a wrong rate, slab or answer. The most useful report names the tool, the values you entered, the result you saw and the result you expected.</p>
<h2>Before you send</h2>
<p>Please do not send passwords, CNIC numbers, bank details, private documents or one-time codes. GetTool never needs them to check a calculator. A screenshot is helpful only if it hides personal information.</p>
<h2>How the form works</h2>
<p>The contact form in the interactive site opens your own email app with the message prepared; nothing is uploaded to GetTool and no personal email address is printed on this page. If your email app does not open, copy your message and send it through the address your email app shows for GetTool.</p>
<h2>What happens next</h2>
<p>Reports about wrong money, tax or rate figures are checked first. New-tool suggestions are judged by whether the job is common, can run safely in the browser, and does not require uploading private files.</p>""",
"privacy": """<p>GetTool is designed so that ordinary tool use does not require an account and does not upload your files. This policy explains the small amount of information a browser and hosting service may still handle.</p>
<h2>Files and tool inputs</h2>
<p>Photos, PDFs, videos, text and numbers entered into tools are processed in your browser on your device. GetTool does not operate an upload server for these tools and does not receive or store those files or inputs.</p>
<h2>Local storage and cache</h2>
<p>Your browser may store preferences such as language, favourite tools and recently used tools, and may cache currency reference rates for up to 6 hours. You can clear this data in your browser settings at any time.</p>
<h2>Analytics and hosting logs</h2>
<p>Analytics (Vercel Web Analytics) loads only after you tap Accept on the consent banner; Reject means it is never loaded and every tool still works. When accepted it records basic visit information only — page visited, referring site, browser and device type, approximate country and time — never your name, email, tool inputs or files. GetTool sets no advertising cookies and does not sell personal information. Your consent choice, theme, language, favourites and the currency-rate cache are stored only in your browser; change consent any time from “Cookie settings” in the footer. The hosting provider may process standard technical logs, such as IP address, browser type and requested page, for security and reliability.</p>
<h2>Questions or complaints</h2>
<p>Privacy questions or complaints: use the contact page. GetTool is a free tools website run from Pakistan with no office address or registered company yet, so the contact form is the way to reach us. The contact form asks only for name, email, topic and message, only to reply, and opens your own email app — nothing is uploaded.</p>
<h2>External services</h2>
<p>Currency rates are fetched from ExchangeRate-API. Opening an external link, such as a source or social page, takes you to that service under its own privacy policy.</p>
<h2>Children and sensitive information</h2>
<p>Do not enter passwords, identity numbers, bank details or one-time codes into tools or contact messages. If you believe personal information was sent by mistake, use the contact page and say what was sent without repeating it.</p>""",
"terms": """<p>By using GetTool you agree to these terms. The tools are provided free of charge, as they are, for personal and ordinary business use.</p>
<h2>No charges, so no refunds</h2>
<p>GetTool is completely free: no price, no subscription, no checkout and no hidden charge, and we never ask for payment or card details. Because nothing is sold, there is nothing to refund or cancel. If a paid feature is ever added, its price, refund and cancellation terms will be shown before any payment and these terms updated first. Currency figures are daily reference rates, not guaranteed or official rates.</p>
<h2>Estimates, not advice</h2>
<p>Calculator, currency, tax, zakat, health, gaming and similar results are estimates based on the values and reference data available when you use them. They are not financial, tax, religious, legal, medical or professional advice. Confirm important figures with the relevant bank, employer, FBR, scholar, clinician or other qualified professional before acting.</p>
<h2>Your files and responsibility</h2>
<p>Files are processed on your device. You are responsible for checking downloaded files, keeping your own copies, and making sure you have the right to use any photo, document, video or text you process.</p>
<h2>Acceptable use</h2>
<p>Do not use GetTool to break the law, infringe another person's rights, attack the site, scrape it in a way that harms availability, or present an estimate as an official document or guaranteed rate.</p>
<h2>Availability and changes</h2>
<p>Tools, reference rates and explanations may be corrected, changed or removed. GetTool does not promise that every tool will always be available or error-free, and is not liable for losses caused by relying on an estimate without checking it.</p>""",
"faq": """<h2>Is GetTool free, and do I need an account?</h2>
<p>Yes, the tools are free and no account or signup is needed. Open a tool page, enter your values, and use the result. Favourite and recent tools are remembered only in your own browser.</p>
<h2>Are my photos, PDFs and videos uploaded?</h2>
<p>No. Photo, PDF, video and text tools process files inside your browser on your device. GetTool does not receive or store them. A large file may still be slow because your phone or computer is doing the work.</p>
<h2>Where does the dollar rate come from?</h2>
<p>Currency pages use reference rates from ExchangeRate-API, cached in your browser for up to 6 hours, with the rate date shown. Bank and open-market rates in Pakistan can differ after margin and fees, so confirm the final rate before exchanging money.</p>
<h2>Which Pakistan salary-tax year does the calculator use?</h2>
<p>The default is tax year 2026-27 under the Finance Act 2026 salaried slabs, with 2025-26 available for comparison. The first Rs 600,000 a year is tax-free, and the 3.2 million to 4.1 million slab starts from a base tax of Rs 316,000. It is an estimate for salaried income only.</p>
<h2>How is zakat calculated?</h2>
<p>The calculator adds cash, bank balance, gold and silver value and business goods, subtracts debts you enter, and applies 2.5% to the zakatable amount. You still need to consider nisab and whether the wealth has been held for a lunar year; ask a scholar for your personal situation.</p>
<h2>Can I merge, split or compress a PDF on my phone?</h2>
<p>Yes. Choose the files, check the page order or page range, and download the result. The work happens on your device, so very large PDFs depend on your phone's memory and browser.</p>
<h2>How do I make a passport-size photo?</h2>
<p>Open the passport photo maker, choose a clear front-facing photo, position the face inside the guide, and download the single photo or printable 4x6 sheet. Requirements differ by office and country, so check the exact size and background before printing.</p>
<h2>Are PUBG and Free Fire sensitivity values official?</h2>
<p>No. They are recommended starting presets based on device and play style. Change one value at a time and test in training or a practice match. A phone without a gyroscope sensor cannot use gyro settings, so use the non-gyro values.</p>
<h2>What does the Smart Video Clipper actually do?</h2>
<p>It analyses loudness peaks and scene changes in your browser to suggest lively moments from a long video. It is action detection, not a cloud AI service, and the video is not uploaded. Always watch a suggested clip before posting it.</p>
<h2>How does the YouTube Transcript Extractor work?</h2>
<p>Paste a transcript or upload an SRT, VTT or TXT caption file for the most reliable result. The tool cleans timestamps and repeated rolling-caption lines, counts the words, and lets you copy or download the text.</p>
<h2>Why does a result differ from another website?</h2>
<p>Check the date, unit, tax year, rate source and whether fees or rounding are included. If the inputs are truly the same and the answer still differs, report the tool and both results through the contact page.</p>
<h2>Can I suggest a new tool?</h2>
<p>Yes. Say what job you repeat, what values you enter, and what answer you need. Tools that can run safely in the browser without uploading private files are the best fit for GetTool.</p>""",
}
# info pages
for name, (t0, desc) in PAGES.items():
    path = "/" + name; title = t0 + " | GetTool"
    extra = INFO_BODIES[name].replace("{TOOLS}", str(len(tools))).replace("{UPDATED}", LAST_UPDATED)
    if name == "faq":
        extra += "<h2>All tool guides</h2><ul>" + "".join(
            f'<li><a href="/{slug_of(t["id"])}">{esc(t["name"])}</a></li>' for t in tools) + "</ul>"
    body = f"""<nav><a href="/">GetTool</a> › {esc(t0)}</nav>
<h1>{esc(t0)}</h1>
<p><strong>Last updated:</strong> {LAST_UPDATED}</p>
{extra}
<p><a href="/">Back to all {len(tools)} free tools →</a></p>"""
    graph = [{"@type": "AboutPage" if name == "about" else "WebPage", "@id": SITE + path + "#page",
              "url": SITE + path, "name": t0, "description": desc,
              "isPartOf": {"@id": SITE + "/#website"}},
             crumbs([("GetTool", "/"), (t0, path)])]
    (OUT / f"{name}.html").write_text(page_html(title, desc, path, body, graph), encoding="utf-8")
    rewrites.append({"source": path, "destination": f"/prerendered/{name}.html"})
    urls.append(path)

(OUT / "vercel-rewrites.json").write_text(json.dumps({"rewrites": rewrites}, indent=2), encoding="utf-8")

# sitemap (all pages incl. categories)
urls += ["/guides", "/guides/pubg-sensitivity-settings", "/guides/usd-to-pkr-rate"]
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in urls:
    pri = "1.0" if u == "/" else ("0.8" if u.startswith("/category/") else "0.7")
    sm.append(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod><priority>{pri}</priority></url>')
sm.append("</urlset>")
(HERE / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
(HERE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")

# ---------- trimmed homepage + fresh currency fallback ----------
trim = src
# remove static full grid cards (JS renderTools refills #grid on Browse/search)
trim = re.sub(r'(<div class="grid" id="grid">).*?(</div>\s*<p class="empty"|</div>\s*<div class="empty")',
              r'\1\2', trim, count=1, flags=re.S)
# remove static FAQ guide list (JS renderGuides refills #toolGuides)
trim = re.sub(r'(<div id="toolGuides"[^>]*>).*?(</div>\s*</section>)', r'\1\2', trim, count=1, flags=re.S)

rate_note = "not refreshed (network)"
try:
    with urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=15) as r:
        fx = json.loads(r.read())
    pkr = fx["rates"]["PKR"]; updated = fx.get("time_last_update_utc", "")[:16]  # Sun, 20 Dec 2026
    d = date.today().strftime("%d %B %Y").lstrip("0")
    # Regex (not hard-coded old date/rate) so daily refresh keeps working
    # after the first run, and every fallback spot stays in sync.
    trim = re.sub(r"100 USD = [\d,]+ PKR · reference rate, \d{1,2} \w+ \d{4}",
                  f"100 USD = {round(100*pkr):,} PKR · reference rate, {d}", trim)
    trim = re.sub(r"Reference rate from \d{1,2} \w+ \d{4} \(1 USD = Rs [\d.]+\)",
                  f"Reference rate from {d} (1 USD = Rs {pkr:.2f})", trim)
    trim = re.sub(r'const FX_SNAPSHOT="[^"]*";', f'const FX_SNAPSHOT="{d}";', trim)
    trim = re.sub(r'(id="convRate"[^>]*value=")[\d.]+(")',
                  rf"\g<1>{pkr:.2f}\g<2>", trim)
    trim = re.sub(r'(\["PKR","Pakistani Rupee","Rs",)[\d.]+(\])',
                  rf"\g<1>{pkr:.2f}\g<2>", trim)
    rate_note = f"1 USD = {pkr} PKR, API updated {updated}"
except Exception as e:
    rate_note = f"fetch failed: {e}"
(HERE / "index-trimmed.html").write_text(trim, encoding="utf-8")

print(f"tools={len(tools)} categories={len(cats)} pages={len(PAGES)} files={len(rewrites)} sitemap_urls={len(urls)}")
print(f"index {len(src)} -> trimmed {len(trim)} bytes; currency fallback: {rate_note}")
