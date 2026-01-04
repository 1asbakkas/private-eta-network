#!/usr/bin/env python3
"""
Simple scraper + data-processing + light AI for this repo.
- Fetches latest releases from ethereum/go-ethereum (GitHub API)
- Processes release notes to compute keyword signals and a simple similarity-based "breaking" score
- Emits JSON report at `checks/geth_releases_report.json`

No external dependencies (only Python stdlib).
"""
import json
import math
import sys
import time
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from html import unescape

REPO = "ethereum/go-ethereum"
GITHUB_API = f"https://api.github.com/repos/{REPO}/releases"
MAX_RELEASES = 20
OUTPUT_PATH = "checks/geth_releases_report.json"

# Seed text for "breaking change" concept (used for simple vector similarity)
BREAKING_SEED = (
    "breaking change deprecate remove rename flag cli deprecated removal "
    "breaking behavior revert minin miner flag removed" 
)

# Keywords that strongly indicate breaking changes for our use-case
KEYWORDS = [
    "breaking",
    "deprecat",
    "remove",
    "rename",
    "flag",
    "miner",
    "mining",
    "cli",
    "withdrawn",
    "unsupported",
    "disable",
]


def fetch_releases(api_url, max_items=MAX_RELEASES, timeout=10):
    req = Request(api_url, headers={"User-Agent": "geth-checker/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            data = resp.read().decode("utf-8")
            releases = json.loads(data)
            return releases[:max_items]
    except HTTPError as e:
        print(f"HTTP error when fetching releases: {e.code} {e.reason}", file=sys.stderr)
        return []
    except URLError as e:
        print(f"URL error when fetching releases: {e}", file=sys.stderr)
        return []
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return []


def normalize_text(s: str) -> str:
    if not s:
        return ""
    s = unescape(s)
    s = s.replace("\r", " ").replace("\n", " ")
    s = s.lower()
    return s


def tokenize(s: str):
    # very simple tokenization: split on non-letters
    import re
    return [t for t in re.split(r"[^a-z0-9]+", s) if t]


def term_freq(tokens):
    tf = {}
    for t in tokens:
        tf[t] = tf.get(t, 0) + 1
    return tf


def cosine_sim(tf1, tf2):
    # compute dot / (||a||*||b||)
    dot = 0.0
    for k, v in tf1.items():
        dot += v * tf2.get(k, 0)
    norm1 = math.sqrt(sum(v * v for v in tf1.values()))
    norm2 = math.sqrt(sum(v * v for v in tf2.values()))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


def compute_breaking_score(release_body: str) -> float:
    text = normalize_text(release_body)
    tokens = tokenize(text)
    tf_release = term_freq(tokens)
    tf_seed = term_freq(tokenize(BREAKING_SEED))
    sim = cosine_sim(tf_release, tf_seed)

    # Keyword signal: count matches
    kw_matches = 0
    for kw in KEYWORDS:
        if kw in text:
            kw_matches += 1

    # combine signals (weights chosen heuristically)
    score = 0.7 * sim + 0.3 * (kw_matches / max(1, len(KEYWORDS)))
    return score


def analyze_releases(releases):
    out = {
        "checked_at": datetime.utcnow().isoformat() + "Z",
        "repo": REPO,
        "releases": [],
    }

    for r in releases:
        tag = r.get("tag_name") or r.get("name")
        name = r.get("name")
        body = r.get("body") or ""
        published = r.get("published_at")
        score = compute_breaking_score(body)
        possible_breaking = score >= 0.12  # threshold tuned conservatively

        out["releases"].append({
            "tag": tag,
            "name": name,
            "published_at": published,
            "score": round(score, 4),
            "possible_breaking": bool(possible_breaking),
            "short_excerpt": normalize_text(body)[:600],
        })
    return out


def save_report(report, path=OUTPUT_PATH):
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Wrote report to {path}")


def main():
    print("Fetching releases from GitHub...", file=sys.stderr)
    releases = fetch_releases(GITHUB_API)
    if not releases:
        print("No releases fetched. Exiting.", file=sys.stderr)
        sys.exit(1)
    report = analyze_releases(releases)
    save_report(report)
    # summary
    risky = [r for r in report["releases"] if r["possible_breaking"]]
    print(f"Checked {len(report['releases'])} releases; possible breaking: {len(risky)}")
    if risky:
        print("Possible breaking releases (tag, score):")
        for r in risky:
            print(f" - {r['tag']}: {r['score']}")


if __name__ == "__main__":
    main()
