"""Show the three public upstream repositories where my PRs most recently merged."""

import json
from pathlib import Path
import re
import subprocess


QUERY = """
query($cursor: String) {
  search(query: "author:Deeeeex is:pr is:merged is:public -user:Deeeeex sort:updated-desc",
         type: ISSUE, first: 50, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { mergedAt updatedAt repository { name url } } }
  }
}
"""
START = "<!-- contributors:start -->"
END = "<!-- contributors:end -->"


def contributor_repositories():
    latest = {}
    command = ["gh", "api", "graphql", "-f", f"query={QUERY}"]
    cursor = []
    while True:
        result = subprocess.check_output(command + cursor, text=True)
        search = json.loads(result)["data"]["search"]
        page = search["nodes"]
        for pr in page:
            repo = pr["repository"]
            url = repo["url"]
            if url not in latest or pr["mergedAt"] > latest[url]["mergedAt"]:
                latest[url] = pr
        matches = sorted(latest.values(), key=lambda pr: (pr["mergedAt"], pr["repository"]["url"]),
                         reverse=True)
        # A merge cannot be newer than its PR's last update.
        if not search["pageInfo"]["hasNextPage"] or (
            len(matches) >= 3 and page[-1]["updatedAt"] < matches[2]["mergedAt"]
        ):
            return [pr["repository"] for pr in matches[:3]]
        cursor = ["-f", "cursor=" + search["pageInfo"]["endCursor"]]


def repository_link(repo):
    name = re.sub(r"([*_])", r"\\\1", repo["name"])
    return f"[{name}]({repo['url']})"


if __name__ == "__main__":
    readme = Path(__file__).resolve().parents[2] / "README.md"
    before, block = readme.read_text(encoding="utf-8").split(START)
    _, after = block.split(END)
    content = " · ".join(repository_link(repo) for repo in contributor_repositories())
    readme.write_text(f"{before}{START}\n{content}\n{END}{after}", encoding="utf-8")
