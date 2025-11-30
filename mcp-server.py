# mcp-github-orchestrator/server.py

# from fastmcp import FastMCP

# mcp = FastMCP("MyServer")

# @mcp.tool
# def hello(name: str) -> str:
#     return f"Hello, {name}!"

# if __name__ == "__main__":
#     # Start an HTTP server on port 8000
#     mcp.run(transport="http", host="127.0.0.1", port=8000)

# This is code change to be detected

# server.py
from fastmcp import FastMCP
import httpx
from typing import List, Optional

# ============================================================
# Hardcoded GitHub Credentials (replace later if needed)
# ============================================================
GITHUB_BASE_URL = "https://api.github.com"


# ============================================================
# Create MCP Server (Exact format requested)
# ============================================================
mcp = FastMCP("GitHubOrchestrator")


# ============================================================
# Helper Function to call GitHub API
# ============================================================
async def github_request(method: str, path: str, params=None, json=None):
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method,
            f"{GITHUB_BASE_URL}{path}",
            params=params,
            json=json,
            headers=headers,
        )

        try:
            data = response.json()
        except Exception:
            data = {"error": response.text}

        if response.status_code >= 400:
            raise RuntimeError(f"GitHub Error {response.status_code}: {data}")

        return data


# ============================================================
#  MCP TOOLS (EXACT DECORATOR FORMAT YOU ASKED FOR)
# ============================================================

@mcp.tool
async def get_last_commit(owner: str, repo: str, branch: str = "main") -> dict:
    """Return the latest commit info from GitHub."""
    commits = await github_request(
        "GET",
        f"/repos/{owner}/{repo}/commits",
        params={"sha": branch, "per_page": 1},
    )
    c = commits[0]

    return {
        "sha": c["sha"],
        "message": c["commit"]["message"],
        "author": c["commit"]["author"]["name"],
        "date": c["commit"]["author"]["date"],
    }


@mcp.tool
async def compare_branches(owner: str, repo: str, base: str, head: str) -> dict:
    """Compare two branches in GitHub."""
    diff = await github_request(
        "GET",
        f"/repos/{owner}/{repo}/compare/{base}...{head}",
    )

    return {
        "status": diff.get("status"),
        "ahead_by": diff.get("ahead_by"),
        "behind_by": diff.get("behind_by"),
        "total_commits": len(diff.get("commits", [])),
        "files_changed": [
            {
                "filename": f["filename"],
                "status": f["status"],
                "additions": f["additions"],
                "deletions": f["deletions"],
            }
            for f in diff.get("files", [])
        ],
    }


@mcp.tool
async def suggest_pr_description(owner: str, repo: str, base: str, head: str) -> dict:
    """Generate a simple PR title/body."""
    title = f"Merge {head} → {base}"
    body = f"""
### Auto-Generated Pull Request
Merging `{head}` into `{base}`.
"""

    return {"title": title, "body": body}


@mcp.tool
async def create_pull_request(
    owner: str,
    repo: str,
    base: str,
    head: str,
    title: str,
    body: str,
    reviewers: Optional[List[str]] = None,
) -> dict:
    """Create a pull request and assign reviewers."""
    pr = await github_request(
        "POST",
        f"/repos/{owner}/{repo}/pulls",
        json={"title": title, "body": body, "head": head, "base": base},
    )

    pr_number = pr["number"]

    if reviewers:
        await github_request(
            "POST",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/requested_reviewers",
            json={"reviewers": reviewers},
        )

    return {
        "pr_url": pr["html_url"],
        "number": pr_number,
        "title": pr["title"],
    }


# ============================================================
# ENTRYPOINT — EXACT FORMAT YOU REQUESTED
# ============================================================
if __name__ == "__main__":
    print("🚀 Starting MCP Server at http://127.0.0.1:8000/mcp")
    mcp.run(transport="http", host="127.0.0.1", port=8000)
