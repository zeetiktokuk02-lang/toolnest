#!/usr/bin/env python3
"""Refresh GetTool's static USD/PKR fallback rate in index.html.

Run daily by GitHub Actions. JavaScript visitors already receive a fresh
ExchangeRate-API rate (cached for 6 hours); this keeps the no-JS/crawler
fallback printed in the HTML less than a day old.
"""
import json
import re
import urllib.request
from datetime import date
from pathlib import Path

path = Path(__file__).resolve().parent / "index.html"
html = path.read_text(encoding="utf-8")

with urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=20) as response:
    payload = json.loads(response.read())
pkr = float(payload["rates"]["PKR"])
today = date.today().strftime("%d %B %Y").lstrip("0")

html, n1 = re.subn(
    r"100 USD = [\d,]+ PKR · reference rate, [^<]+",
    f"100 USD = {round(100 * pkr):,} PKR · reference rate, {today}",
    html,
    count=1,
)
html, n2 = re.subn(
    r"Reference rate from [^(]+ \(1 USD = Rs [\d.]+\)",
    f"Reference rate from {today} (1 USD = Rs {pkr:.2f})",
    html,
    count=1,
)
html, n4 = re.subn(
    r'(<input id="convRate"[^>]*value=")[\d.]+(")',
    rf"\g<1>{pkr:.2f}\g<2>",
    html,
    count=1,
)
html, n5 = re.subn(
    r'(\["PKR","Pakistani Rupee","Rs",)[\d.]+(\])',
    rf"\g<1>{pkr:.2f}\g<2>",
    html,
    count=1,
)
html, n3 = re.subn(
    r'const FX_SNAPSHOT="[^"]+";',
    f'const FX_SNAPSHOT="{today}";',
    html,
    count=1,
)
if not (n1 and n2 and n3 and n4 and n5):
    raise SystemExit(f"fallback markers not found: {n1}, {n2}, {n3}, {n4}, {n5}")

path.write_text(html, encoding="utf-8")
print(f"Static fallback refreshed: 1 USD = {pkr:.2f} PKR on {today}")
