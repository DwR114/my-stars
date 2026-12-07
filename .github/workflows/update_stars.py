#!/usr/bin/env python3
"""Fetch all public repositories starred by DwR114 and generate README.md."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "DwR114")
README = Path("README.md")
API = f"https://api.github.com/users/{USERNAME}/starred"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "my-stars-readme-generator",
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    HEADERS["Authorization"] = f"Bearer {token}"

def fetch_all():
    repos = []
    page = 1
    while True:
        url = f"{API}?per_page=100&page={page}"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                batch = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise SystemExit(
                f"GitHub API returned HTTP {exc.code}. "
                "Check username, API availability, or token permissions."
            )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
        time.sleep(0.15)
    return repos

def category(repo):
    name = (repo.get("name") or "").lower()
    desc = (repo.get("description") or "").lower()
    lang = (repo.get("language") or "").lower()
    topics = " ".join(repo.get("topics") or []).lower()
    text = " ".join((name, desc, lang, topics))

    rules = [
        ("AI / 机器学习", ["ai", "llm", "gpt", "machine-learning", "deep-learning", "transformer", "模型", "人工智能"]),
        ("机器人 / 自动化", ["astrbot", "bot", "robot", "automation", "chatbot"]),
        ("Minecraft / 游戏", ["minecraft", "mc-", "game", "gaming", "unity", "unreal", "scp"]),
        ("开发工具", ["developer-tool", "devtools", "cli", "editor", "vscode", "ide", "debug"]),
        ("Web / 前端", ["react", "vue", "svelte", "nextjs", "frontend", "web", "html", "css"]),
        ("系统 / 运维", ["docker", "linux", "server", "self-hosted", "homelab", "nginx", "sysadmin"]),
        ("Python", ["python"]),
        ("其他编程语言", ["rust", "golang", "go ", "typescript", "javascript", "java", "c++", "c#"]),
    ]
    for label, keywords in rules:
        if any(word in text for word in keywords):
            return label
    if lang:
        return f"{lang} 项目"
    return "其他项目"

def esc(value):
    return str(value or "").replace("|", r"\|").replace("\n", " ").strip()

def main():
    repos = fetch_all()
    grouped = defaultdict(list)
    for repo in repos:
        grouped[category(repo)].append(repo)

    categories = sorted(grouped, key=lambda key: (-len(grouped[key]), key.lower()))
    index = "\n".join(
        f"- [{esc(cat)}](#{anchor(cat)}) · {len(grouped[cat])}"
        for cat in categories
    ) or "- 暂无公开 Star 仓库"

    sections = []
    for cat in categories:
        items = sorted(grouped[cat], key=lambda r: (r.get("full_name") or "").lower())
        lines = [f"### {cat}", ""]
        for repo in items:
            full = repo.get("full_name", "unknown/unknown")
            url = repo.get("html_url", f"https://github.com/{full}")
            desc = esc(repo.get("description")) or "暂无项目简介"
            language = esc(repo.get("language")) or "未标注语言"
            stars = repo.get("stargazers_count", 0)
            lines.append(f"- **[{full}]({url})** — {desc}  ")
            lines.append(f"  <sub>{language} · ⭐ {stars:,}</sub>")
        sections.append("\n".join(lines))

    content = README.read_text(encoding="utf-8") if README.exists() else "# ⭐ GitHub Stars\n"
    content = replace_between(content, "<!-- CATEGORY_INDEX -->", "<!-- STARRED_REPOSITORIES -->", index)
    content = replace_after(content, "<!-- STARRED_REPOSITORIES -->",
                            "\n\n".join(sections) if sections else "_目前没有可显示的公开 Star 仓库。_")
    content += f"\n\n---\n<sub>共收录 {len(repos)} 个公开 Star 仓库 · 最后同步：{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</sub>\n"
    README.write_text(content, encoding="utf-8")
    print(f"Updated README.md with {len(repos)} repositories across {len(categories)} categories.")

def anchor(text):
    return text.lower().replace(" / ", "-").replace(" ", "-")

def replace_between(text, start, end, replacement):
    a = text.find(start)
    b = text.find(end)
    if a < 0 or b < 0 or b <= a:
        raise SystemExit("README markers are missing or out of order.")
    return text[:a + len(start)] + "\n" + replacement + "\n\n" + text[b:]

def replace_after(text, marker, replacement):
    pos = text.find(marker)
    if pos < 0:
        raise SystemExit("README marker is missing.")
    # Discard the previously generated list and footer to avoid duplicate timestamps.
    return text[:pos + len(marker)] + "\n\n" + replacement.rstrip() + "\n"

if __name__ == "__main__":
    main()
