"""Show the three most recently merged public pull requests outside my own repos."""

import html
import json
from pathlib import Path
import re
import subprocess


QUERY = """
query($cursor: String) {
  search(query: "author:Deeeeex is:pr is:merged is:public -user:Deeeeex sort:updated-desc",
         type: ISSUE, first: 50, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { title url mergedAt updatedAt repository { name } } }
  }
}
"""
START = "<!-- merged-prs:start -->"
END = "<!-- merged-prs:end -->"


def recent_merges():
    matches = []
    command = ["gh", "api", "graphql", "-f", f"query={QUERY}"]
    cursor = []
    while True:
        result = subprocess.check_output(command + cursor, text=True)
        search = json.loads(result)["data"]["search"]
        page = search["nodes"]
        matches.extend(page)
        matches.sort(key=lambda pr: (pr["mergedAt"], pr["url"]), reverse=True)
        # A merge cannot be newer than its PR's last update.
        if not search["pageInfo"]["hasNextPage"] or (
            len(matches) >= 3 and page[-1]["updatedAt"] < matches[2]["mergedAt"]
        ):
            return matches[:3]
        cursor = ["-f", "cursor=" + search["pageInfo"]["endCursor"]]


def markdown_text(value):
    escaped = html.escape(" ".join(value.split()), quote=False)
    return re.sub(r"([\\\[\]*_`~])", r"\\\1", escaped)


def contribution(pr):
    title = re.sub(r"^(?:feat|fix|docs|test|refactor|perf|chore)(?:\([^)]*\))?!?:\s+",
                   "", pr["title"], flags=re.IGNORECASE)
    title = title[:1].upper() + title[1:]
    return f"- **{markdown_text(pr['repository']['name'])}** · [{markdown_text(title)}]({pr['url']})"


if __name__ == "__main__":
    readme = Path(__file__).resolve().parents[2] / "README.md"
    before, block = readme.read_text(encoding="utf-8").split(START)
    _, after = block.split(END)
    items = [contribution(pr) for pr in recent_merges()]
    content = "\n".join(items) or "No merged public pull requests yet."
    readme.write_text(f"{before}{START}\n{content}\n{END}{after}", encoding="utf-8")
