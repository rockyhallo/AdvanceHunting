#!/usr/bin/env python3
"""Shadow IT / Shadow AI watcher.

Checks three sources for new items that match the products and themes in
tutorials/case-study-shadow-it.md, and opens one GitHub issue per new item:

  1. CISA Known Exploited Vulnerabilities (KEV) catalog  -> "exploited" CVEs
  2. NVD CVE API 2.0 (recently published CVEs)            -> new CVEs
  3. Security news RSS feeds                              -> new attacks / breaches

Duplicates are skipped by checking existing issue titles that carry the label.
Standard library only. Run locally with --dry-run to just print matches.

Environment:
  GITHUB_TOKEN, GITHUB_REPOSITORY  (needed unless --dry-run)
  NVD_API_KEY                      (optional; raises NVD rate limit)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

LABEL = "shadow-it-watch"

# Products typically deployed as shadow IT / shadow AI (see the case study).
PRODUCT_KEYWORDS = [
    "langflow", "n8n", "ollama", "mcp-remote", "mcp inspector",
    "model context protocol", "ray", "anyscale", "jupyter", "gradio",
    "flowise", "open webui", "comfyui", "litellm", "vllm", "dify",
    "salesloft", "drift", "context.ai",
]

# Themes for news articles (attacks rather than CVEs).
NEWS_THEMES = [
    "shadow it", "shadow ai", "oauth token", "oauth app", "third-party integration",
    "saas breach", "exposed instances", "unsecured ai", "mcp server",
] + PRODUCT_KEYWORDS

NEWS_FEEDS = [
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://www.securityweek.com/feed/",
    "https://www.darkreading.com/rss.xml",
]

KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
UA = "shadowit-watch/1.0"


def _patterns(words):
    # Whole-word match for every keyword so "ray" does not hit "array".
    return [(w, re.compile(rf"\b{re.escape(w.lower())}\b")) for w in words]


PRODUCT_PATS = _patterns(PRODUCT_KEYWORDS)
NEWS_PATS = _patterns(NEWS_THEMES)


def matches(text: str, pats) -> list[str]:
    t = (text or "").lower()
    return sorted({w for w, p in pats if p.search(t)})


def http_get(url: str, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


# ---------------------------------------------------------------- sources
def check_kev(since: dt.date) -> list[dict]:
    data = json.loads(http_get(KEV_URL))
    return filter_kev(data, since)


def filter_kev(data: dict, since: dt.date) -> list[dict]:
    out = []
    for v in data.get("vulnerabilities", []):
        added = dt.date.fromisoformat(v["dateAdded"])
        if added < since:
            continue
        blob = " ".join([v.get("vendorProject", ""), v.get("product", ""),
                         v.get("vulnerabilityName", ""), v.get("shortDescription", "")])
        hits = matches(blob, PRODUCT_PATS)
        if not hits:
            continue
        out.append({
            "key": v["cveID"],
            "title": f"[KEV] {v['cveID']} {v.get('vendorProject','')} {v.get('product','')} actively exploited",
            "body": (
                f"**{v['cveID']}** was added to the CISA KEV catalog on {v['dateAdded']}.\n\n"
                f"- Vendor/product: {v.get('vendorProject')} / {v.get('product')}\n"
                f"- Name: {v.get('vulnerabilityName')}\n"
                f"- Description: {v.get('shortDescription')}\n"
                f"- Required action: {v.get('requiredAction')} (due {v.get('dueDate')})\n"
                f"- Ransomware use: {v.get('knownRansomwareCampaignUse')}\n"
                f"- Matched keywords: {', '.join(hits)}\n\n"
                f"NVD: https://nvd.nist.gov/vuln/detail/{v['cveID']}\n"
            ),
        })
    return out


def check_nvd(since: dt.date, until: dt.date) -> list[dict]:
    key = os.environ.get("NVD_API_KEY")
    headers = {"apiKey": key} if key else {}
    delay = 0.7 if key else 6.5  # NVD: 5 req / 30 s without a key
    seen, out = set(), []
    for kw in PRODUCT_KEYWORDS:
        q = urllib.parse.urlencode({
            "keywordSearch": kw,
            "pubStartDate": f"{since.isoformat()}T00:00:00.000",
            "pubEndDate": f"{until.isoformat()}T23:59:59.999",
            "resultsPerPage": 200,
        })
        try:
            data = json.loads(http_get(f"{NVD_URL}?{q}", headers))
        except Exception as e:  # keep going on one bad keyword
            print(f"NVD query '{kw}' failed: {e}", file=sys.stderr)
            time.sleep(delay)
            continue
        for item in filter_nvd(data):
            if item["key"] not in seen:
                seen.add(item["key"])
                out.append(item)
        time.sleep(delay)
    return out


def filter_nvd(data: dict) -> list[dict]:
    out = []
    for wrap in data.get("vulnerabilities", []):
        c = wrap["cve"]
        desc = next((d["value"] for d in c.get("descriptions", []) if d["lang"] == "en"), "")
        hits = matches(desc, PRODUCT_PATS)
        if not hits:  # keywordSearch is fuzzy; require a real match
            continue
        score, sev = None, None
        for k in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30"):
            m = c.get("metrics", {}).get(k)
            if m:
                score = m[0]["cvssData"].get("baseScore")
                sev = m[0]["cvssData"].get("baseSeverity")
                break
        out.append({
            "key": c["id"],
            "title": f"[CVE] {c['id']} ({sev or 'unscored'} {score or ''}) {', '.join(hits)}".replace("  ", " "),
            "body": (
                f"**{c['id']}**, published {c.get('published','')[:10]}\n\n"
                f"- CVSS: {score} {sev}\n- Matched keywords: {', '.join(hits)}\n\n"
                f"> {desc}\n\nNVD: https://nvd.nist.gov/vuln/detail/{c['id']}\n"
            ),
        })
    return out


def check_news(since: dt.date) -> list[dict]:
    out = []
    for url in NEWS_FEEDS:
        try:
            out += filter_feed(http_get(url), since)
        except Exception as e:
            print(f"feed {url} failed: {e}", file=sys.stderr)
    return out


def filter_feed(xml_bytes: bytes, since: dt.date) -> list[dict]:
    from email.utils import parsedate_to_datetime
    out = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        desc = re.sub(r"<[^>]+>", "", it.findtext("description") or "")[:600]
        pub = it.findtext("pubDate")
        try:
            if pub and parsedate_to_datetime(pub).date() < since:
                continue
        except (TypeError, ValueError):
            pass
        hits = matches(f"{title} {desc}", NEWS_PATS)
        if not hits:
            continue
        cves = sorted(set(re.findall(r"CVE-\d{4}-\d{4,7}", f"{title} {desc}")))
        out.append({
            "key": link,
            "title": f"[News] {title}"[:240],
            "body": (
                f"{desc.strip()}\n\n- Link: {link}\n- Published: {pub}\n"
                f"- Matched themes: {', '.join(hits)}\n"
                + (f"- CVEs mentioned: {', '.join(cves)}\n" if cves else "")
            ),
        })
    return out


# ---------------------------------------------------------------- GitHub
def gh(method: str, path: str, payload: dict | None = None):
    req = urllib.request.Request(
        f"https://api.github.com{path}", method=method,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Accept": "application/vnd.github+json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"null")


def existing_keys(repo: str) -> str:
    """Concatenate titles and bodies of all labelled issues, for dedup."""
    blob, page = [], 1
    while True:
        items = gh("GET", f"/repos/{repo}/issues?labels={LABEL}&state=all&per_page=100&page={page}")
        if not items:
            break
        blob += [f"{i['title']}\n{i.get('body') or ''}" for i in items]
        page += 1
    return "\n".join(blob)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2, help="look-back window")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    today = dt.datetime.now(dt.timezone.utc).date()
    since = today - dt.timedelta(days=a.days)

    found = []
    for name, fn in (("KEV", lambda: check_kev(since)),
                     ("NVD", lambda: check_nvd(since, today)),
                     ("News", lambda: check_news(since))):
        try:
            items = fn()
            print(f"{name}: {len(items)} match(es)")
            found += items
        except Exception as e:
            print(f"{name} failed: {e}", file=sys.stderr)

    if a.dry_run:
        for f in found:
            print("-", f["title"])
        return 0

    repo = os.environ["GITHUB_REPOSITORY"]
    known = existing_keys(repo)
    created = 0
    for f in found:
        if f["key"] in known:
            continue
        gh("POST", f"/repos/{repo}/issues",
           {"title": f["title"], "body": f["body"] + f"\n<!-- key: {f['key']} -->\n", "labels": [LABEL]})
        known += "\n" + f["key"]
        created += 1
    print(f"Created {created} new issue(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
