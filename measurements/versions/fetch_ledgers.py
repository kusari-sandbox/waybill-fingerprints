"""Fetch OpenSSL's own symbol ledgers, one per release series (waybill spec 1963, section 5).

Usage (from the repository root; needs the network):
    python3 -I -B measurements/versions/fetch_ledgers.py

For the last release of each OpenSSL series, `util/libcrypto.num` is fetched
at the tag's commit and written, byte for byte, to
`observations/ledgers/openssl/<tag>/libcrypto.num`. `index.json` beside them
records each file's tag, commit, URL and SHA-256.

`TAGS` names the last release of each series as `git ls-remote --tags
https://github.com/openssl/openssl` listed them on 2026-12-15. The commit is
asked of the remote again here and must match, so a moved tag fails.

A ledger is OpenSSL's own record of what a release exports. Nothing here
reads a binary.
"""

import hashlib
import json
import pathlib
import subprocess
import sys
import urllib.request

OUT = pathlib.Path("observations/ledgers/openssl")
REPO = "https://github.com/openssl/openssl"
RAW = "https://raw.githubusercontent.com/openssl/openssl/{commit}/util/libcrypto.num"
# series -> (tag, the commit the tag names)
TAGS = {
    "1.1": ("OpenSSL_1_1_1w", "e04bd3433fd84e1861bf258ea37928d9845e6a86"),
    "3.0": ("openssl-3.0.22", "a279090b9cd6b682a5a178410765a63e619fa2d9"),
    "3.1": ("openssl-3.1.8", "77e6daafbad639584e1e4877172b3f9a777966dd"),
    "3.2": ("openssl-3.2.6", "86874e2ee18ccc14aa518bffa178ebada9c66c86"),
    "3.3": ("openssl-3.3.7", "204165c1550d3aa0f49395af654124cec2bbabf9"),
    "3.4": ("openssl-3.4.8", "e72c946f6f6d94c8ba5119acb25340b7b6b2073f"),
    "3.5": ("openssl-3.5.10", "938b2b47eb2a7c2d12fd0f23aa14b560249883ca"),
    "3.6": ("openssl-3.6.5", "c8bd5a57108599ac650bbae77fcabe3109dab2e8"),
    "4.0": ("openssl-4.0.4", "17b1bb350226597ba99c8670164dc63576f0d715"),
    "4.1": ("openssl-4.1.1", "e6d19b7ea82019f3b12f1dc6c291e4d7bda36e39"),
}


def remote_commit(tag):
    out = subprocess.run(["git", "ls-remote", REPO, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"],
                         capture_output=True, text=True, check=True).stdout.split()
    shas = dict(zip(out[1::2], out[0::2]))
    return shas.get(f"refs/tags/{tag}^{{}}") or shas.get(f"refs/tags/{tag}")


def main():
    index = []
    for series, (tag, commit) in TAGS.items():
        got = remote_commit(tag)
        if got != commit:
            print(f"FAIL: {tag} names {got}, expected {commit}", file=sys.stderr)
            return 1
        url = RAW.format(commit=commit)
        with urllib.request.urlopen(url, timeout=60) as r:
            raw = r.read()
        d = OUT / tag
        d.mkdir(parents=True, exist_ok=True)
        (d / "libcrypto.num").write_bytes(raw)
        index.append({"series": series, "tag": tag, "commit": commit, "url": url,
                      "path": f"{tag}/libcrypto.num", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
        print(f"{series:4} {tag:16} {len(raw):7} bytes {index[-1]['sha256']}")
    (OUT / "index.json").write_text(json.dumps({"schema": "ledgers/v1", "ledgers": index}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
