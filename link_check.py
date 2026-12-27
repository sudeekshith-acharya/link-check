"""link-check: test a list of URLs and report which ones are broken.

Point it at the links on a page, a README, or a file of URLs, and it prints
the status of each one, the address it finally landed on after redirects,
and a clear OK or FAIL. Exit code is 1 when anything failed, so it can run in
a pre-publish check.

Standard library only. Python 3.8 and up.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Dict, List, Optional

USER_AGENT = "link-check/1.0 (+https://github.com/sudeekshith-acharya/link-check)"


def check_url(url: str, timeout: float = 10.0) -> Dict[str, object]:
    """Fetch one URL and report what happened.

    The body is never read, only the headers, so this stays cheap even on
    large pages. Redirects are followed, and the final address is reported.
    """
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT}, method="GET"
    )
    result: Dict[str, object] = {
        "url": url,
        "ok": False,
        "status": None,
        "final_url": None,
        "error": None,
    }
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result["status"] = response.status
            result["final_url"] = response.geturl()
            result["ok"] = 200 <= response.status < 400
    except urllib.error.HTTPError as error:
        result["status"] = error.code
        result["final_url"] = error.geturl()
        result["error"] = str(error.reason)
    except urllib.error.URLError as error:
        result["error"] = str(error.reason)
    except (TimeoutError, OSError) as error:
        result["error"] = str(error)
    return result


def check_all(urls: List[str], timeout: float = 10.0) -> List[Dict[str, object]]:
    """Check every URL in order. A failure never stops the run."""
    return [check_url(url, timeout=timeout) for url in urls]


def read_urls(path: str) -> List[str]:
    """Read one URL per line, ignoring blanks and # comments."""
    urls = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls


def print_report(results: List[Dict[str, object]]) -> None:
    """Print one line per URL, then a summary."""
    for item in results:
        mark = "OK  " if item["ok"] else "FAIL"
        status = item["status"] if item["status"] is not None else "----"
        line = "{0} {1}  {2}".format(mark, str(status).ljust(4), item["url"])
        if item["final_url"] and item["final_url"] != item["url"]:
            line += "\n         -> {0}".format(item["final_url"])
        if item["error"]:
            line += "\n         {0}".format(item["error"])
        print(line)

    failed = sum(1 for item in results if not item["ok"])
    print("\n{0} checked, {1} failed".format(len(results), failed))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a list of URLs and report the broken ones."
    )
    parser.add_argument("urls", nargs="*", help="URLs to check")
    parser.add_argument(
        "--file", help="read URLs from this file, one per line, # for comments"
    )
    parser.add_argument(
        "--timeout", type=float, default=10.0, help="seconds per request (default 10)"
    )
    parser.add_argument(
        "--json", action="store_true", help="print the results as JSON"
    )
    args = parser.parse_args(argv)

    urls = list(args.urls)
    if args.file:
        try:
            urls.extend(read_urls(args.file))
        except OSError as error:
            print("cannot read {0}: {1}".format(args.file, error), file=sys.stderr)
            return 1

    if not urls:
        parser.error("give at least one URL, or use --file")

    results = check_all(urls, timeout=args.timeout)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_report(results)
    return 0 if all(item["ok"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
