geth_checker
=============

Simple tool for this repo that:

- fetches latest releases from `ethereum/go-ethereum` via the GitHub API
- processes release notes and computes a heuristic "breaking" score
- writes `checks/geth_releases_report.json` for CI or humans to inspect

Usage:

```bash
python3 scripts/geth_checker/check_releases.py
```

The script uses only the Python standard library so it runs on GitHub Actions without extra deps.
