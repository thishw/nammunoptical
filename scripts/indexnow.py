#!/usr/bin/env python3
"""Submit every sitemap URL to IndexNow (Bing, Naver, Yandex … share submissions).

  python3 scripts/indexnow.py                     # read the live sitemap, POST to api.indexnow.org
  python3 scripts/indexnow.py --sitemap dist/sitemap-0.xml --dry-run   # local check: print the payload

The key is the existing public/<32 hex>.txt file (served at the site root; public by design).
Exit 0 on HTTP 200/202, 1 otherwise. pages.yml runs this after a successful deploy with
continue-on-error, so a failed submission never fails the deployment.
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.request

SITE = "https://nammunoptical.com"
ENDPOINT = "https://api.indexnow.org/indexnow"
ROOT = pathlib.Path(__file__).resolve().parent.parent
LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def find_key() -> str:
    keys = [p.stem for p in (ROOT / "public").glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        sys.exit(f"[indexnow] expected exactly one public/<32 hex>.txt key file, found {keys}")
    key = keys[0]
    if (ROOT / "public" / f"{key}.txt").read_text().strip() != key:
        sys.exit("[indexnow] key file content does not match its name")
    return key


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "nammunoptical-indexnow"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def sitemap_urls(source: str) -> list[str]:
    """source = a local sitemap file, or empty for the live sitemap-index."""
    if source:
        return LOC_RE.findall(pathlib.Path(source).read_text(encoding="utf-8"))
    urls: list[str] = []
    for sm in LOC_RE.findall(fetch(f"{SITE}/sitemap-index.xml")):
        urls += LOC_RE.findall(fetch(sm))
    return urls


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitemap", default="", help="local sitemap file instead of the live sitemap-index")
    ap.add_argument("--dry-run", action="store_true", help="print the payload, do not POST")
    args = ap.parse_args()

    key = find_key()
    urls = sorted({u for u in sitemap_urls(args.sitemap) if u.startswith(SITE + "/")})
    if not urls:
        print("[indexnow] no URLs in sitemap", file=sys.stderr)
        return 1
    payload = {
        "host": SITE.removeprefix("https://"),
        "key": key,
        "keyLocation": f"{SITE}/{key}.txt",
        "urlList": urls[:10000],
    }
    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print(f"[indexnow] dry run: {len(payload['urlList'])} URLs")
        return 0
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    print(f"[indexnow] POST {ENDPOINT} urls={len(payload['urlList'])} -> HTTP {status}")
    return 0 if status in (200, 202) else 1


if __name__ == "__main__":
    sys.exit(main())
