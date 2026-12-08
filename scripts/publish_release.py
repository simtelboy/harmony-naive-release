#!/usr/bin/env python3
"""Create (or reuse) a GitHub release and upload one asset without the gh CLI."""
import json
import os
import sys
import urllib.error
import urllib.request

tag = sys.argv[1]
asset = sys.argv[2]
repo = os.environ["GITHUB_REPOSITORY"]
token = os.environ["GITHUB_TOKEN"]
api = "https://api.github.com/repos/%s" % repo


def request(url, data=None, content_type="application/json", method="GET"):
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "Content-Type": content_type,
        "User-Agent": "atlantis-release-builder",
    })
    with urllib.request.urlopen(req) as resp:
        body = resp.read().decode()
        return json.loads(body) if body else {}


def delete(url):
    req = urllib.request.Request(url, method="DELETE", headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "atlantis-release-builder",
    })
    with urllib.request.urlopen(req) as resp:
        resp.read()


try:
    release = request(
        api + "/releases",
        json.dumps({"tag_name": tag, "name": tag, "prerelease": False}).encode(),
        method="POST",
    )
except urllib.error.HTTPError as e:
    if e.code != 422:
        raise
    # Tag/release already exists from an earlier run: reuse it and replace the asset.
    release = request(api + "/releases/tags/" + tag)

asset_name = os.path.basename(asset)
for old in release.get("assets", []):
    if old.get("name") == asset_name:
        delete(old["url"])

upload = release["upload_url"].split("{")[0] + "?name=" + asset_name
with open(asset, "rb") as f:
    body = f.read()
request(upload, body, "application/octet-stream", method="POST")
print("released", tag, asset_name, len(body), "bytes")
