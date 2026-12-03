import json
import urllib.parse
import urllib.request
from datetime import date

CDX = "https://web.archive.org/cdx/search/cdx"
USER_AGENT = "data-exposure-auditor (academic research)"
LAST_DAY_BEFORE_GDPR = "20180524"


def cdx_query(domain: str, limit: int = 100000) -> str:
    params = {
        "url": f"{domain}/*",
        "output": "json",
        "filter": ["mimetype:application/pdf", "statuscode:200"],
        "collapse": "urlkey",
        "fl": "original,timestamp",
        "to": LAST_DAY_BEFORE_GDPR,
        "limit": limit,
    }
    return CDX + "?" + urllib.parse.urlencode(params, doseq=True)


def first_seen(timestamp: str) -> date:
    return date(int(timestamp[:4]), int(timestamp[4:6]), int(timestamp[6:8]))


def parse_cdx(text: str) -> list:
    rows = json.loads(text) if text.strip() else []
    return [{"url": url, "first_seen": first_seen(timestamp)} for url, timestamp in rows[1:]]


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.read().decode("utf-8")


def list_documents(domain: str, fetcher=fetch, limit: int = 100000) -> list:
    return parse_cdx(fetcher(cdx_query(domain, limit)))
