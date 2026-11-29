"""Build a GitHub profile from public contributions, using only the standard library."""

import json
import hashlib
import os
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from visuals import active_days, build_visuals, hero_description

ROOT = Path(__file__).resolve().parents[1]
LOGIN = "primerch"
QUERY = """
query($login:String!, $cursor:String) {
  user(login:$login) {
    pullRequests(first:100, after:$cursor, orderBy:{field:CREATED_AT,direction:DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title url state mergedAt createdAt updatedAt additions deletions
        repository { nameWithOwner isPrivate owner { login } }
      }
    }
  }
}
"""

# Human summaries of already-public PRs. Future contributions fall back to their titles.
SUMMARIES = {
    "https://github.com/ChristopherVR/emf-converter/pull/34": "Add a regression check for Node canvas bundler directives",
    "https://github.com/convex/rag/pull/120": "Fix a type-only import for build compatibility",
    "https://github.com/ChristopherVR/ooxml/pull/241": "Preserve fills and strokes after PPTX animations",
    "https://github.com/ChristopherVR/pptx-viewer/pull/185": "Restore authored PowerPoint playback and rendering",
    "https://github.com/opentypejs/opentype.js/pull/883": "Route ES module consumers to the ESM build",
    "https://github.com/convex/better-auth/pull/460": "Keep token refresh pending during temporary outages",
    "https://github.com/convex/convex-backend/pull/631": "Fix auth configuration races during token retrieval",
    "https://github.com/brijeshb42/monaco-vim/pull/176": "Handle Vim keys before native editor shortcuts",
}

COAUTHORED_COMMITS = {
    "https://github.com/ChristopherVR/emf-converter/pull/34": (
        "1667beeb78a8466f957a23142879f793e5e83619",
        "Co-authored the Node canvas bundling fix and contributed its package regression check",
    ),
}


def public_external(prs, login=LOGIN):
    """Never persist private repositories or count our own repositories as upstream."""
    return [
        pr for pr in prs
        if not pr["repository"]["isPrivate"]
        and pr["repository"]["owner"]["login"].casefold() != login.casefold()
    ]


def fetch_pull_requests(token, login=LOGIN):
    cursor = None
    results = []
    while True:
        payload = {"query": QUERY, "variables": {"login": login, "cursor": cursor}}
        request = Request(
            "https://api.github.com/graphql",
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": f"{login}-profile",
            },
        )
        with urlopen(request, timeout=45) as response:
            data = json.load(response)
        if data.get("errors"):
            raise RuntimeError("GitHub rejected the contribution query; keeping existing profile")
        connection = data["data"]["user"]["pullRequests"]
        results.extend(public_external(connection["nodes"], login))
        if not connection["pageInfo"]["hasNextPage"]:
            return results
        next_cursor = connection["pageInfo"]["endCursor"]
        if not next_cursor or next_cursor == cursor:
            raise RuntimeError("GitHub returned an invalid pagination cursor")
        cursor = next_cursor


def text(value):
    for old, new in (("\\", "\\\\"), ("|", "\\|"), ("[", "\\["), ("]", "\\]"), ("<", "&lt;"), (">", "&gt;")):
        value = value.replace(old, new)
    return " ".join(value.splitlines())


def date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(ZoneInfo("Asia/Shanghai"))


def search(query):
    return "https://github.com/pulls?q=" + quote(f"is:pr author:{LOGIN} is:public -user:{LOGIN} {query}", safe="")


def rows(prs, merged=False, limit=10, full_names=False):
    if not prs:
        return "No pull requests here yet.\n"
    headers = "| Project / PR | Contribution | Merged on (UTC+8) |\n| --- | --- | --- |\n" if merged else "| Project / PR | Contribution |\n| --- | --- |\n"
    output = []
    for pr in prs[:limit] if limit else prs:
        name = pr["repository"]["nameWithOwner"]
        project = text(name if full_names else name.split("/", 1)[1])
        summary = text(SUMMARIES.get(pr["url"], pr["title"]))
        row = f"| [{project} #{pr['number']}]({pr['url']}) | {summary} |"
        if merged:
            row += f" {date(pr['mergedAt']):%Y-%m-%d} |"
        output.append(row)
    return headers + "\n".join(output) + "\n"


def coauthored_rows(prs):
    output = []
    for pr in prs:
        entry = COAUTHORED_COMMITS.get(pr["url"])
        if entry is None:
            continue
        sha, summary = entry
        repository = pr["repository"]["nameWithOwner"]
        project = text(repository.split("/", 1)[1])
        commit_url = f"https://github.com/{repository}/commit/{sha}"
        output.append(f"- **[{project} · {sha[:7]}]({commit_url})** — {summary} ([PR #{pr['number']}]({pr['url']})).")
    return "\n".join(output)


def artwork(name, alt, width="100%", category='brand', responsive=True):
    base = f"https://raw.githubusercontent.com/{LOGIN}/{LOGIN}/main/assets"

    def asset(suffix=''):
        filename = f"{name}{suffix}.svg"
        path = ROOT / 'assets' / category / filename
        version = hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.is_file() else 'pending'
        return f'{base}/{category}/{filename}?v={version}'

    alt = escape(alt, quote=True)
    if responsive:
        # Keep viewport selection in HTML and theme selection inside the SVG.
        # At 768px GitHub restores the sidebar and the README gets narrower.
        narrow_queries = ('(max-width: 620px)', '(min-width: 768px) and (max-width: 919px)')
        narrow = ', '.join(narrow_queries)
        sources = ''
        if name == 'hero':
            # The enclosing browser preference is not shared with every SVG image document.
            reduced = '(prefers-reduced-motion: reduce)'
            narrow_reduced = ', '.join(f'{query} and {reduced}' for query in narrow_queries)
            sources = f'  <source media="{narrow_reduced}" srcset="{asset("-static-mobile")}">\n'
            sources += f'  <source media="{reduced}" srcset="{asset("-static")}">\n'
        return f'''<picture>
{sources}  <source media="{narrow}" srcset="{asset('-mobile')}">
  <img alt="{alt}" src="{asset()}" width="{width}">
</picture>'''
    return f'''<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{asset('-dark')}">
  <source media="(prefers-color-scheme: light)" srcset="{asset('-light')}">
  <img alt="{alt}" src="{asset('-light')}" width="{width}">
</picture>'''


def render(prs, activity=None):
    prs = public_external(prs)
    merged = sorted((pr for pr in prs if pr["state"] == "MERGED"), key=lambda pr: pr["mergedAt"], reverse=True)
    opened = sorted((pr for pr in prs if pr["state"] == "OPEN"), key=lambda pr: pr["updatedAt"], reverse=True)
    merged_projects = len({pr["repository"]["nameWithOwner"] for pr in merged})
    additions = sum(pr["additions"] for pr in merged)
    deletions = sum(pr["deletions"] for pr in merged)
    latest = max((pr["updatedAt"] for pr in prs), default=None)
    latest_pr = f"Latest PR activity: {date(latest):%Y-%m-%d %H:%M} UTC+8" if latest else "No public upstream PRs yet"
    activity = activity or {'lifetimeContributions': 0, 'lastYearContributions': 0, 'anonymousPrivateLastYear': 0, 'asOf': 'not yet refreshed'}
    pr_word = 'pull request' if len(merged) == 1 else 'pull requests'
    project_word = 'project' if merged_projects == 1 else 'projects'
    accepted = [
        f"- **[{text(pr['repository']['nameWithOwner'])} #{pr['number']}]({pr['url']})** — {text(SUMMARIES.get(pr['url'], pr['title']))}."
        for pr in merged[:10]
    ]
    coauthored = coauthored_rows(prs)
    if coauthored:
        accepted.insert(0, coauthored)
    accepted_text = '\n'.join(accepted) or 'No accepted upstream changes yet.'
    history = f'https://github.com/{LOGIN}/{LOGIN}/blob/main/HISTORY.md'
    return f"""{artwork('hero', hero_description(activity))}

[Portfolio](https://reacherw.com/) · [Upstream history]({history})

## Selected projects

- **[SupaSchool](https://supaschool.org/)** — A multi-campus platform for coding lessons, online judging, and homework review. [Classroom walkthrough](https://reacherw.com/?project=supaschool)
- **[Blink Approval](https://www.blinkapproval.com/)** — Collect client feedback on specific passages, compare draft versions, and track approvals.
- **[Imminfo](https://imminfo.com.au/)** — A five-language immigration site with assessment forms and submission receipts.
- **[BarPilot](https://reacherw.com/?project=barpilot)** — Practice written law exam answers and see which sentences earned marks.
- **[CSP Algo](https://cspalgo.com/en)** — Step through 114 interactive algorithm lessons with diagrams and synchronized C++ code.
- **[Reacher CSP Bootcamp](https://cspj.study/)** — A 58-lesson C++ course library with downloadable slides and offline classroom playback.
- **[Five Dads Coding School](https://wugenaiba.com/)** — A school site that lets families compare courses and book trial classes with the right campus.
- **[GESP Exam Assessment](https://gesp.primerch.workers.dev/)** — Match exam questions to the C++ syllabus and open the supporting pages. [Source](https://github.com/{LOGIN}/gesp-exam-assessment)

## Upstream contributions

**{len(merged)} {pr_word} merged across {merged_projects} {project_word}** · [{len(opened)} open]({search('is:open sort:updated-desc')})

{accepted_text}

[All public upstream pull requests]({history})

## GitHub activity

**{activity['lastYearContributions']:,} GitHub contributions in the past year** across **{active_days(activity.get('days', []))}**. The past-year total includes **{activity['anonymousPrivateLastYear']:,} anonymous private contributions**.

**{activity['lifetimeContributions']:,} lifetime contributions.**

<details>
<summary>Language breakdown and counting method</summary>

{artwork('stats', 'GitHub Stats Extended lifetime contributions and public pull requests', '400', 'extended', False)}
{artwork('languages', 'GitHub Stats Extended language distribution by public source-code bytes', '400', 'extended', False)}

- **Lifetime contributions** include the anonymized private activity shared on my GitHub profile.
- **Past-year activity** uses GitHub's reported total, which includes qualifying commits, pull requests, issues, and other activity. The banner plots one bar per visible calendar day on a logarithmic scale.
- **Anonymous private contributions** are aggregate activity counts. No private repository names, commit messages, paths, or code are published.
- **Public PRs** on the Stats Extended card cover all public repositories. The upstream section counts public repositories owned by others.
- **Public language mix** measures source-code bytes in public repositories, excluding forks and this profile repository.
- **Merged code changes** total **+{additions:,} / −{deletions:,} lines** across merged upstream PR diffs, including tests.

Statistics are generated by [GitHub Stats Extended](https://github.com/stats-organization/github-stats-extended) with its [official Action](https://github.com/stats-organization/github-readme-stats-action). [GitHub's contribution rules](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference).

</details>

<sub>Activity updated {activity['asOf']} · {latest_pr} · [Activity workflow](https://github.com/{LOGIN}/{LOGIN}/actions/workflows/update-profile.yml)</sub>
"""


def render_history(prs):
    prs = public_external(prs)
    merged = sorted((pr for pr in prs if pr["state"] == "MERGED"), key=lambda pr: pr["mergedAt"], reverse=True)
    opened = sorted((pr for pr in prs if pr["state"] == "OPEN"), key=lambda pr: pr["updatedAt"], reverse=True)
    closed = sorted((pr for pr in prs if pr["state"] == "CLOSED"), key=lambda pr: pr["updatedAt"], reverse=True)
    coauthored = coauthored_rows(prs)
    coauthored_section = f"## Co-authored upstream commits\n\n{coauthored}\n\n" if coauthored else ''
    return f"""# Contribution history

[Back to my profile](https://github.com/{LOGIN})

Every public upstream PR, with the most recent merges first. This page refreshes automatically with the profile. A merged PR moves from the open list into the merged history on the next successful sync.

{len(prs)} pull requests across {len({pr['repository']['nameWithOwner'] for pr in prs})} repositories · {len(merged)} merged · {len(opened)} open · {len(closed)} closed

{coauthored_section}## Merged contributions

{rows(merged, merged=True, limit=None, full_names=True)}
## Open pull requests

{rows(opened, limit=None, full_names=True)}
## Closed without merging

{rows(closed, limit=None, full_names=True)}
Public upstream repositories only. This history has no entry limit. Earlier snapshots remain in this repository's Git history.
"""


def main():
    if '--render-only' in sys.argv:
        prs = json.loads((ROOT / 'data/contributions.json').read_text())
        activity = json.loads((ROOT / 'data/activity.json').read_text())
        build_visuals(prs, activity)
        (ROOT / 'README.md').write_text(render(prs, activity))
        (ROOT / 'HISTORY.md').write_text(render_history(prs))
        return
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN or GITHUB_TOKEN is required")
    prs = fetch_pull_requests(token)
    # Both files are prepared only after every API page has succeeded.
    history = render_history(prs)
    data = json.dumps(prs, ensure_ascii=False, indent=2) + "\n"
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/contributions.json").write_text(data)
    (ROOT / "HISTORY.md").write_text(history)
    if (ROOT / 'data/activity.json').exists() and (ROOT / 'assets/extended/stats-dark.svg').exists():
        activity = json.loads((ROOT / 'data/activity.json').read_text())
        build_visuals(prs, activity)
        (ROOT / 'README.md').write_text(render(prs, activity))
    print(f"Profile generated from {len(prs)} public external pull requests")


if __name__ == "__main__":
    main()
