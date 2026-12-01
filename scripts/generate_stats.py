#!/usr/bin/env python3
"""Generate tokyonight-themed GitHub Stats & Top Languages SVGs via GitHub GraphQL API."""

import html
import json
import os
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "syntechkorea")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests(first: 1) {
      totalCount
    }
    issues(first: 1) {
      totalCount
    }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_stats(username: str, token: str) -> dict:
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "syntechkorea-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def compute_rank(commits: int, prs: int, issues: int, stars: int, contributed: int) -> tuple[str, float]:
    score = commits * 0.5 + prs * 4.0 + issues * 2.0 + stars * 3.0 + contributed * 5.0
    if score >= 500:
        return "A+", 0.88
    if score >= 250:
        return "A", 0.80
    if score >= 120:
        return "A-", 0.72
    if score >= 60:
        return "B+", 0.62
    return "B", 0.50


def fmt_num(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return f"{n:,}"


def render_stats_svg(user: dict) -> str:
    contrib = user["contributionsCollection"]
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = user["pullRequests"]["totalCount"]
    issues = user["issues"]["totalCount"]
    contributed = user["repositoriesContributedTo"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])

    rank, ratio = compute_rank(commits, prs, issues, stars, contributed)
    circ = 2 * 3.14159265 * 40
    dash_offset = circ * (1 - ratio)

    rows = [
        ("Total Stars Earned:", fmt_num(stars), "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z"),
        ("Total Commits (Year):", fmt_num(commits), "M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z"),
        ("Total PRs:", fmt_num(prs), "M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z"),
        ("Total Issues:", fmt_num(issues), "M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm9 3a1 1 0 11-2 0 1 1 0 012 0zm-.25-6.25a.75.75 0 00-1.5 0v3.5a.75.75 0 001.5 0v-3.5z"),
        ("Contributed to:", fmt_num(contributed), "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8z"),
    ]

    row_svg = []
    for i, (label, val, icon_path) in enumerate(rows):
        y = 58 + i * 25
        row_svg.append(
            f'  <g transform="translate(25, {y})">\n'
            f'    <svg width="16" height="16" viewBox="0 0 16 16" fill="#bf91f3"><path fill-rule="evenodd" d="{icon_path}"/></svg>\n'
            f'    <text x="25" y="12.5" class="stat bold">{html.escape(label)}</text>\n'
            f'    <text x="210" y="12.5" class="stat bold" text-anchor="end">{html.escape(val)}</text>\n'
            f'  </g>'
        )

    title = html.escape(f"{user['login']}'s GitHub Stats")
    return f"""<svg width="450" height="195" viewBox="0 0 450 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #70a5fd; }}
    .stat {{ font: 600 14px 'Segoe UI', Ubuntu, "Helvetica Neue", Sans-Serif; fill: #38bdae; }}
    .bold {{ font-weight: 700; }}
    .rank-text {{ font: 800 24px 'Segoe UI', Ubuntu, Sans-Serif; fill: #38bdae; }}
  </style>
  <rect x="0.5" y="0.5" rx="4.5" height="194" width="449" fill="#1a1b27" stroke="#1a1b27"/>
  <text x="25" y="35" class="header">{title}</text>
{chr(10).join(row_svg)}
  <g transform="translate(355, 110)">
    <circle cx="0" cy="0" r="40" fill="none" stroke="#70a5fd" stroke-width="6" opacity="0.2"/>
    <circle cx="0" cy="0" r="40" fill="none" stroke="#70a5fd" stroke-width="6"
            stroke-dasharray="{circ:.2f}" stroke-dashoffset="{dash_offset:.2f}"
            stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="8" text-anchor="middle" class="rank-text">{rank}</text>
  </g>
</svg>
"""


def render_langs_svg(user: dict) -> str:
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#70a5fd"

    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    total_bytes = sum(v for _, v in top) or 1

    bar_x = 25.0
    bar_w = 300.0
    bar_segments = []
    cur_x = bar_x
    for name, size in top:
        w = bar_w * (size / total_bytes)
        bar_segments.append(
            f'    <rect x="{cur_x:.2f}" y="55" width="{max(w, 1.5):.2f}" height="8" fill="{colors[name]}"/>'
        )
        cur_x += w

    legend_items = []
    for i, (name, size) in enumerate(top):
        col = i % 2
        row = i // 2
        x = 25 + col * 155
        y = 92 + row * 28
        pct = size / total_bytes * 100
        legend_items.append(
            f'  <g transform="translate({x}, {y})">\n'
            f'    <circle cx="5" cy="6" r="5" fill="{colors[name]}"/>\n'
            f'    <text x="16" y="10" class="lang-name">{html.escape(name)} {pct:.2f}%</text>\n'
            f'  </g>'
        )

    return f"""<svg width="350" height="195" viewBox="0 0 350 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #70a5fd; }}
    .lang-name {{ font: 400 11.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: #38bdae; }}
  </style>
  <defs>
    <clipPath id="bar-clip">
      <rect x="25" y="55" width="300" height="8" rx="4"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" rx="4.5" height="194" width="349" fill="#1a1b27" stroke="#1a1b27"/>
  <text x="25" y="35" class="header">Most Used Languages</text>
  <g clip-path="url(#bar-clip)">
{chr(10).join(bar_segments)}
  </g>
{chr(10).join(legend_items)}
</svg>
"""


def main() -> int:
    user = fetch_stats(USERNAME, TOKEN)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "github-stats.svg").write_text(render_stats_svg(user), encoding="utf-8")
    (OUT_DIR / "top-langs.svg").write_text(render_langs_svg(user), encoding="utf-8")
    print(f"Generated {OUT_DIR / 'github-stats.svg'} and {OUT_DIR / 'top-langs.svg'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
