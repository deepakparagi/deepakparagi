"""Generate live Obsidian/Cyan GitHub profile SVG metrics and heatmap from GraphQL API."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "deepakparagi")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    following { totalCount }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        url
        description
        stargazerCount
        forkCount
        pushedAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = {
    "NONE": "#0E111A",
    "FIRST_QUARTILE": "#1E1B4B",
    "SECOND_QUARTILE": "#4338CA",
    "THIRD_QUARTILE": "#0891B2",
    "FOURTH_QUARTILE": "#22D3EE",
}


def fetch_graphql() -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required to query GitHub GraphQL API")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "deepakparagi-profile-metrics",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload["data"]["user"]


def render_metrics_svg(user: dict, total_stars: int) -> str:
    repos = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    cc = user["contributionsCollection"]
    contribs = cc["contributionCalendar"]["totalContributions"]
    commits = cc["totalCommitContributions"]

    return f"""<svg width="470" height="190" viewBox="0 0 470 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="470" height="190" fill="#06080E" stroke="#E2E6F0" stroke-opacity="0.1"/>
  <text x="24" y="34" fill="#22D3EE" font-family="ui-monospace, monospace" font-size="11" letter-spacing="2">GITHUB TELEMETRY</text>
  <text x="446" y="34" text-anchor="end" fill="#64748B" font-family="ui-monospace, monospace" font-size="11">@{html.escape(user['login'])}</text>
  <line x1="24" y1="48" x2="446" y2="48" stroke="#E2E6F0" stroke-opacity="0.08"/>

  <text x="24" y="84" fill="#64748B" font-family="ui-monospace, monospace" font-size="10" letter-spacing="1.4">PUBLIC REPOS</text>
  <text x="24" y="110" fill="#FFFFFF" font-family="sans-serif" font-size="26" font-weight="700">{repos}</text>

  <text x="175" y="84" fill="#64748B" font-family="ui-monospace, monospace" font-size="10" letter-spacing="1.4">CONTRIBUTIONS (1Y)</text>
  <text x="175" y="110" fill="#22D3EE" font-family="sans-serif" font-size="26" font-weight="700">{contribs}</text>

  <text x="342" y="84" fill="#64748B" font-family="ui-monospace, monospace" font-size="10" letter-spacing="1.4">COMMITS (1Y)</text>
  <text x="342" y="110" fill="#A5B4FC" font-family="sans-serif" font-size="26" font-weight="700">{commits}</text>

  <line x1="24" y1="130" x2="446" y2="130" stroke="#E2E6F0" stroke-opacity="0.06"/>
  <text x="24" y="160" fill="#94A3B8" font-family="ui-monospace, monospace" font-size="12">STARS: <tspan fill="#FFFFFF">{total_stars}</tspan>   ·   FOLLOWERS: <tspan fill="#FFFFFF">{followers}</tspan></text>
</svg>
"""


def render_languages_svg(lang_bytes: dict[str, tuple[int, str]]) -> str:
    total = sum(v[0] for v in lang_bytes.values()) or 1
    top = sorted(lang_bytes.items(), key=lambda kv: kv[1][0], reverse=True)[:6]

    bar_segments = []
    x = 24.0
    bar_w = 422.0
    for idx, (name, (size, color)) in enumerate(top):
        seg_w = (size / total) * bar_w
        if idx == len(top) - 1:
            seg_w = max(0.0, 24.0 + bar_w - x)
        bar_segments.append(f'<rect x="{x:.1f}" y="66" width="{seg_w:.1f}" height="6" fill="{color}"/>')
        x += seg_w

    rows = []
    for i, (name, (size, color)) in enumerate(top):
        col = i % 2
        row = i // 2
        rx = 24 + col * 218
        ry = 104 + row * 30
        pct = (size / total) * 100
        rows.append(
            f'<circle cx="{rx + 5}" cy="{ry - 4}" r="4" fill="{color}"/>'
            f'<text x="{rx + 16}" y="{ry}" fill="#E2E6F0" font-family="sans-serif" font-size="12">{html.escape(name)}</text>'
            f'<text x="{rx + 195}" y="{ry}" text-anchor="end" fill="#64748B" font-family="ui-monospace, monospace" font-size="11">{pct:.1f}%</text>'
        )

    return f"""<svg width="470" height="190" viewBox="0 0 470 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="470" height="190" fill="#06080E" stroke="#E2E6F0" stroke-opacity="0.1"/>
  <text x="24" y="34" fill="#A5B4FC" font-family="ui-monospace, monospace" font-size="11" letter-spacing="2">VERIFIED LANGUAGES</text>
  <text x="446" y="34" text-anchor="end" fill="#64748B" font-family="ui-monospace, monospace" font-size="11">BYTE VOLUME</text>
  <line x1="24" y1="48" x2="446" y2="48" stroke="#E2E6F0" stroke-opacity="0.08"/>

  <rect x="24" y="66" width="422" height="6" fill="#131722"/>
  {''.join(bar_segments)}
  {''.join(rows)}
</svg>
"""


def render_heatmap_svg(user: dict, updated: str) -> str:
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-52:]
    total = cal["totalContributions"]
    cells = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            cx = 28 + wi * 17.4
            cy = 58 + di * 16
            fill = LEVEL_COLORS.get(day["contributionLevel"], "#0E111A")
            cells.append(f'<rect x="{cx:.1f}" y="{cy}" width="12.5" height="12.5" rx="2" fill="{fill}"/>')

    return f"""<svg width="960" height="192" viewBox="0 0 960 192" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="960" height="192" fill="#06080E" stroke="#E2E6F0" stroke-opacity="0.1"/>
  <text x="28" y="34" fill="#22D3EE" font-family="ui-monospace, monospace" font-size="11" letter-spacing="2">CONTRIBUTION MATRIX · {total} CONTRIBUTIONS (12M)</text>
  <text x="932" y="34" text-anchor="end" fill="#64748B" font-family="ui-monospace, monospace" font-size="11">SYNCED {updated}</text>
  {''.join(cells)}
</svg>
"""


def update_readme_recent(repos: list[dict], updated: str) -> None:
    readme = ROOT / "README.md"
    if not readme.exists():
        return
    content = readme.read_text(encoding="utf-8")
    lines = ["| Repository | Language | Last Push |", "|:---|:---|:---|"]
    for repo in repos[:5]:
        lang = (repo.get("primaryLanguage") or {}).get("name") or "Docs"
        pushed = (repo.get("pushedAt") or "")[:10]
        lines.append(f"| [**{repo['name']}**]({repo['url']}) | `{lang}` | `{pushed}` |")
    block = (
        "<!-- LIVE_RECENT_START -->\n"
        + "\n".join(lines)
        + f"\n\n<sub>Auto-synced via GitHub Actions on {updated}</sub>\n<!-- LIVE_RECENT_END -->"
    )
    updated_content = re.sub(
        r"<!-- LIVE_RECENT_START -->.*?<!-- LIVE_RECENT_END -->",
        block,
        content,
        flags=re.S,
    )
    readme.write_text(updated_content, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    user = fetch_graphql()
    repos = user["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    lang_bytes: dict[str, tuple[int, str]] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#64748B"
            prev_size, prev_color = lang_bytes.get(name, (0, color))
            lang_bytes[name] = (prev_size + edge["size"], prev_color)

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")
    (ASSETS / "metrics-card.svg").write_text(render_metrics_svg(user, total_stars), encoding="utf-8")
    (ASSETS / "languages-card.svg").write_text(render_languages_svg(lang_bytes), encoding="utf-8")
    (ASSETS / "contributions-heatmap.svg").write_text(render_heatmap_svg(user, updated), encoding="utf-8")
    update_readme_recent(repos, updated)
    print(f"Updated profile SVGs for @{USERNAME} ({len(repos)} public non-fork repos, {total_stars} stars)")


if __name__ == "__main__":
    main()
