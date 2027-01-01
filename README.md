# link-check

![tests](https://img.shields.io/github/actions/workflow/status/sudeekshith-acharya/link-check/tests.yml?branch=main&label=tests)

A small command line tool that takes a list of URLs and tells you which ones are broken. It prints the status code, the address each link finally lands on after redirects, and a clear OK or FAIL. The exit code is 1 when anything failed, so it can sit in a pre-publish check.

I wrote it because the links that break are never the ones you remember: the demo URL on an old project, the screenshot in a README, the Codespaces badge. Checking twenty by hand in a browser is slow and you stop doing it.

## What it prints

```
OK   200   https://sudeekshith-acharya.github.io/
OK   200   https://sudeekshith-acharya.github.io/shadow-ai-agent/
FAIL 404   https://example.com/definitely-not-here
         Not Found

3 checked, 1 failed
```

When a link redirects, the line underneath shows where it ended up:

```
OK   200   http://example.com/old
         -> https://example.com/new
```

## Run it

```bash
python3 link_check.py https://example.com https://example.com/missing
python3 link_check.py --file links.txt
python3 link_check.py --file links.txt --json
python3 link_check.py --file links.txt --timeout 5
```

`links.txt` is one URL per line; blank lines and lines starting with `#` are skipped.

Python 3.8 or newer. Nothing to install.

## How it decides

- It sends a normal GET and reads only the headers, so the body of a page is never downloaded.
- 2xx and 3xx count as OK, everything else counts as FAIL. A 404 that redirects to a 200 is OK, because that is what a visitor sees.
- Connection refused, DNS failure and timeouts are failures with no status code, and they never stop the rest of the list from running.
- Every request sends an honest User-Agent with the repo URL in it, so a site owner can see who knocked.

## Tests

```bash
python3 -m unittest -v
```

Eight tests, standard library `unittest`. They start a real local HTTP server on a random port with three routes (a 200, a redirect and a 404) and check the tool against it, including that one bad URL does not stop the run, that an unreachable host is a failure rather than a crash, and that the exit code is right in both directions.

## What it does not do

- No JavaScript. A page that only renders links after scripts run looks empty to it.
- No login, no cookies, no forms.
- No crawling. It checks the URLs you give it, not the links inside a page.
- No retries. One request per URL, so a flaky site shows up as a failure.

## Files

| File | What it is |
| --- | --- |
| `link_check.py` | the whole tool: the request, the report, the command line |
| `test_link_check.py` | the tests, with a local server built in |
| `links.example.txt` | a starter list to try it on |

MIT licensed.
