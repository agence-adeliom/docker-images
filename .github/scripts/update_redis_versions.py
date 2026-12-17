#!/usr/bin/env python3
"""Check Docker Hub for new Redis minor versions and update build_redis.yml's matrix."""

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

WORKFLOW_FILE = Path(__file__).resolve().parent.parent / "workflows" / "build_redis.yml"
# Read tags from the registry API, not from the hub.docker.com web API: the latter answers
# 403 Forbidden to GitHub-hosted runners (anti-bot filtering), so this check never ran.
REGISTRY = "https://registry-1.docker.io"
TOKEN_URL = "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/redis:pull"
TAGS_URL = REGISTRY + "/v2/library/redis/tags/list?n=1000"
USER_AGENT = "agence-adeliom-docker-images/redis-version-check"
VERSION_LINE_RE = re.compile(r'(version:\s*\[)([^\]]*)(\])')
MINOR_TAG_RE = re.compile(r'^(\d+)\.(\d+)-alpine$')


def fetch_json(url, token=None):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response), response.headers.get("Link")


def next_page_url(link_header):
    # The registry paginates with a header like: Link: </v2/...?last=x&n=1000>; rel="next"
    if not link_header:
        return None
    match = re.search(r'<([^>]+)>;\s*rel="next"', link_header)
    return urllib.parse.urljoin(REGISTRY, match.group(1)) if match else None


def fetch_available_minor_versions():
    token = fetch_json(TOKEN_URL)[0]["token"]
    versions = set()
    url = TAGS_URL
    while url:
        payload, link_header = fetch_json(url, token)
        for tag in payload.get("tags") or []:
            match = MINOR_TAG_RE.match(tag)
            if match:
                versions.add((int(match.group(1)), int(match.group(2))))
        url = next_page_url(link_header)
    return versions


def main():
    content = WORKFLOW_FILE.read_text()
    match = VERSION_LINE_RE.search(content)
    if not match:
        print("Could not find the redis matrix version line", file=sys.stderr)
        sys.exit(1)

    current_versions = [
        tuple(int(part) for part in v.strip().strip('"').split("."))
        for v in match.group(2).split(",")
        if v.strip()
    ]
    minimum_version = min(current_versions)

    available_versions = fetch_available_minor_versions()
    new_versions = {
        v for v in available_versions
        if v >= minimum_version and v not in current_versions
    }

    if not new_versions:
        print("No new Redis versions found")
        return

    merged_versions = sorted(set(current_versions) | new_versions)
    rendered = ", ".join(f'"{major}.{minor}"' for major, minor in merged_versions)
    updated_content = content[: match.start()] + f"version: [{rendered}]" + content[match.end():]
    WORKFLOW_FILE.write_text(updated_content)

    added = ", ".join(f"{major}.{minor}" for major, minor in sorted(new_versions))
    print(f"Added Redis version(s): {added}")

    github_output = sys.argv[1] if len(sys.argv) > 1 else None
    if github_output:
        with open(github_output, "a") as fh:
            fh.write(f"added_versions={added}\n")


if __name__ == "__main__":
    main()
