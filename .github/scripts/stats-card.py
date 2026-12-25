"""Generate a GitHub stats card with a rank grade (S, A+ ... C), styled to match the profile.

Stands in for github-readme-stats, whose public instance is offline. The grade uses that
project's ranking formula, so it matches the familiar A+/B+/C+ cards.
Uses only the standard library.
usage: GITHUB_TOKEN=... python3 stats-card.py <username> <out.svg>
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape

LOGIN, OUT = sys.argv[1], sys.argv[2]
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    name
    contributionsCollection { totalCommitContributions totalPullRequestReviewContributions }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) { totalCount }
    pullRequests(first: 1) { totalCount }
    openIssues: issues(states: OPEN) { totalCount }
    closedIssues: issues(states: CLOSED) { totalCount }
    followers { totalCount }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, orderBy: {field: STARGAZERS, direction: DESC}) {
      nodes { stargazerCount }
      pageInfo { hasNextPage endCursor }
    }
  }
}"""


def graphql(variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-stats-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def fetch():
    user, stars, after = None, 0, None
    while True:
        page = graphql({"login": LOGIN, "after": after})
        user = user or page
        repos = page["repositories"]
        stars += sum(n["stargazerCount"] for n in repos["nodes"])
        if not repos["pageInfo"]["hasNextPage"] or repos["nodes"][-1]["stargazerCount"] == 0:
            break
        after = repos["pageInfo"]["endCursor"]
    cc = user["contributionsCollection"]
    return {
        "name": (user["name"] or LOGIN).title() if (user["name"] or "").isupper() else (user["name"] or LOGIN),
        "stars": stars,
        "commits": cc["totalCommitContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["openIssues"]["totalCount"] + user["closedIssues"]["totalCount"],
        "contributed": user["repositoriesContributedTo"]["totalCount"],
        "followers": user["followers"]["totalCount"],
    }


def rank(s):
    """github-readme-stats rank (default: commits from the last year)."""
    def exp_cdf(x):
        return 1 - 2 ** -x

    def log_cdf(x):
        return x / (1 + x)

    parts = [  # (weight, cdf value)
        (2, exp_cdf(s["commits"] / 250)),
        (3, exp_cdf(s["prs"] / 50)),
        (1, exp_cdf(s["issues"] / 25)),
        (1, exp_cdf(s["reviews"] / 2)),
        (4, log_cdf(s["stars"] / 50)),
        (1, log_cdf(s["followers"] / 10)),
    ]
    percentile = (1 - sum(w * v for w, v in parts) / sum(w for w, _ in parts)) * 100
    for threshold, level in zip([1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100],
                                ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]):
        if percentile <= threshold:
            return level, percentile
    return "C", percentile


# octicons, 16x16
ICONS = {
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "commit": "M1.643 3.143.427 1.927A.25.25 0 0 0 0 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 0 0 .177-.427L2.715 4.215a6.5 6.5 0 1 1-1.18 4.458.75.75 0 1 0-1.493.154 8.001 8.001 0 1 0 1.6-5.684ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "issue": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
}

# profile palette
BG, LINE2, TEXT, TEXT2, MUTED = "#0a1120", "#2b3f61", "#e6edf7", "#a3b1c6", "#6b7a93"
SKY, GOLD, MINT, CORAL, TEAL = "#7cc4ec", "#e8c46a", "#86d4b0", "#ec9a7f", "#6dcdcf"


def render(s):
    level, percentile = rank(s)
    W, H, RX = 495, 195, 14
    rows = [
        ("star", GOLD, "Total Stars Earned", s["stars"]),
        ("commit", SKY, "Total Commits (last year)", s["commits"]),
        ("pr", MINT, "Total PRs", s["prs"]),
        ("issue", CORAL, "Total Issues", s["issues"]),
        ("repo", TEAL, "Contributed to (last year)", s["contributed"]),
    ]
    body = []
    for i, (icon, color, label, value) in enumerate(rows):
        y = 62 + i * 25
        body.append(
            f'<g class="row" style="animation-delay:{0.15 + i * 0.12:.2f}s">'
            f'<path transform="translate(25 {y - 12.5}) scale(.875)" fill="{color}" d="{ICONS[icon]}"/>'
            f'<text x="48" y="{y}" fill="{TEXT2}">{escape(label)}:</text>'
            f'<text x="275" y="{y}" fill="{TEXT}" font-weight="700" text-anchor="end">{value:,}</text></g>')
    R, CX, CY = 46, 395, 104
    circ = 2 * 3.141592653589793 * R
    progress = max(0.0, min(100.0, 100 - percentile))
    dash = circ * (1 - progress / 100)
    title = f"{s['name']}'s GitHub Stats"
    updated = datetime.now(timezone.utc).strftime("%b %d, %Y")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">Rank {level} (top {percentile:.0f}%). Stars {s['stars']}, commits in the last year {s['commits']}, pull requests {s['prs']}, issues {s['issues']}, contributed to {s['contributed']} repositories in the last year.</desc>
<defs>
<style>
text{{font:400 14px 'Segoe UI',Ubuntu,'Helvetica Neue',Sans-Serif}}
.title{{font-weight:600;font-size:17px}}
.row{{opacity:0;animation:rise .5s ease-out forwards}}
@keyframes rise{{from{{opacity:0;transform:translateX(-8px)}}to{{opacity:1;transform:none}}}}
.ring{{stroke-dasharray:{circ:.2f};stroke-dashoffset:{circ:.2f};animation:fill 1.4s cubic-bezier(.3,.7,.3,1) .3s forwards}}
@keyframes fill{{to{{stroke-dashoffset:{dash:.2f}}}}}
.grade{{opacity:0;animation:pop .6s ease-out .9s forwards;transform-box:fill-box;transform-origin:center}}
@keyframes pop{{from{{opacity:0;transform:scale(.7)}}to{{opacity:1;transform:none}}}}
.halo{{opacity:.12;animation:halo 4s ease-in-out 1.6s infinite;transform-box:fill-box;transform-origin:center}}
@keyframes halo{{0%,100%{{opacity:.12}}50%{{opacity:.26}}}}
@media (prefers-reduced-motion:reduce){{.row,.grade{{opacity:1;animation:none}}.ring{{animation:none;stroke-dashoffset:{dash:.2f}}}.halo{{animation:none}}}}
</style>
<linearGradient id="edge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9c5ea" stop-opacity=".7"/><stop offset=".5" stop-color="#79a6dc" stop-opacity=".4"/><stop offset="1" stop-color="#79a6dc" stop-opacity=".26"/></linearGradient>
<linearGradient id="top" x1="0" y1="0" x2="{W}" y2="0" gradientUnits="userSpaceOnUse"><stop offset=".08" stop-color="{SKY}" stop-opacity="0"/><stop offset=".38" stop-color="{SKY}" stop-opacity=".85"/><stop offset=".62" stop-color="{GOLD}" stop-opacity=".85"/><stop offset=".92" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>
<linearGradient id="arc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{SKY}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>
<radialGradient id="glow"><stop offset=".55" stop-color="{GOLD}" stop-opacity="0"/><stop offset=".8" stop-color="{GOLD}" stop-opacity=".7"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
</defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX}" fill="{BG}" stroke="url(#edge)" stroke-width="1.5"/>
<line x1="{RX}" y1="1" x2="{W - RX}" y2="1" stroke="url(#top)" stroke-width="1.3"/>
<text x="25" y="33" class="title" fill="{SKY}">{escape(title)}</text>
{''.join(body)}
<circle class="halo" cx="{CX}" cy="{CY}" r="{R + 14}" fill="url(#glow)"/>
<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="{LINE2}" stroke-width="6"/>
<circle class="ring" cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="url(#arc)" stroke-width="6" stroke-linecap="round" transform="rotate(-90 {CX} {CY})"/>
<g class="grade"><text x="{CX}" y="{CY + 10}" text-anchor="middle" fill="{TEXT}" style="font-size:30px;font-weight:700">{level}</text></g>
<text x="{CX}" y="{CY + R + 24}" text-anchor="middle" fill="{MUTED}" style="font-size:11px;letter-spacing:1px">TOP {percentile:.0f}%</text>
<text x="{W - 16}" y="{H - 10}" text-anchor="end" fill="{MUTED}" opacity=".6" style="font-size:9px">updated {updated}</text>
</svg>
"""
    return svg, level, percentile


stats = fetch()
svg, level, percentile = render(stats)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(svg)
print(f"{OUT}: rank {level} (top {percentile:.1f}%) {stats}")
