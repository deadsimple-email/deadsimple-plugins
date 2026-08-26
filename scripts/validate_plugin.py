#!/usr/bin/env python3
"""Validate the Dead Simple Email plugin repo before publishing.

Checks manifests across all four hosts, that declared paths resolve, that skill
frontmatter is well formed, that the two MCP config copies agree, and that
versions are in step. Exits non-zero on any error.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MANIFESTS = {
    "cursor": ".cursor-plugin/plugin.json",
    "claude": ".claude-plugin/plugin.json",
    "codex": ".codex-plugin/plugin.json",
    "open": ".plugin/plugin.json",
}
MCP_COPIES = ["mcp.json", ".mcp.json"]
REQUIRED_FIELDS = ["name", "version", "description", "author", "license"]

errors: list[str] = []
warnings: list[str] = []


def load(rel: str):
    path = ROOT / rel
    if not path.exists():
        errors.append(f"{rel}: missing")
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        errors.append(f"{rel}: invalid JSON ({exc})")
        return None


def check_manifests() -> dict:
    loaded = {}
    for host, rel in MANIFESTS.items():
        data = load(rel)
        if data is None:
            continue
        loaded[host] = data
        for field in REQUIRED_FIELDS:
            if not data.get(field):
                errors.append(f"{rel}: missing required field '{field}'")
        author = data.get("author")
        if isinstance(author, dict) and not author.get("name"):
            errors.append(f"{rel}: author.name is required")
        for key in ("skills", "mcpServers", "logo", "composerIcon"):
            value = data.get(key)
            if isinstance(value, str):
                check_path(rel, key, value)
        interface = data.get("interface", {})
        for key in ("logo", "composerIcon"):
            if isinstance(interface.get(key), str):
                check_path(rel, f"interface.{key}", interface[key])

    names = {h: d.get("name") for h, d in loaded.items()}
    if len(set(names.values())) > 1:
        errors.append(f"manifest names disagree: {names}")
    versions = {h: d.get("version") for h, d in loaded.items()}
    if len(set(versions.values())) > 1:
        errors.append(f"manifest versions disagree: {versions}")
    return loaded


def check_path(manifest: str, key: str, value: str) -> None:
    if value.startswith("/") or ".." in value:
        errors.append(f"{manifest}: {key} must be relative and inside the plugin ({value})")
        return
    if not (ROOT / value.lstrip("./")).exists():
        errors.append(f"{manifest}: {key} points at a missing path ({value})")


def check_mcp() -> None:
    contents = []
    for rel in MCP_COPIES:
        data = load(rel)
        if data is None:
            continue
        contents.append((rel, data))
        servers = data.get("mcpServers", {})
        if not servers:
            errors.append(f"{rel}: no mcpServers declared")
        for name, cfg in servers.items():
            url = cfg.get("url", "")
            if not url.startswith("https://"):
                errors.append(f"{rel}: server '{name}' must use https")
            blob = json.dumps(cfg)
            for pattern, label in ((r"dse_[A-Za-z0-9]{8,}", "API key"),
                                   (r"whsec_[A-Za-z0-9]{8,}", "webhook secret")):
                if re.search(pattern, blob):
                    errors.append(f"{rel}: server '{name}' contains a literal {label}")
    if len(contents) == 2 and contents[0][1] != contents[1][1]:
        errors.append(f"{MCP_COPIES[0]} and {MCP_COPIES[1]} have drifted apart")


def check_skills() -> None:
    skills_dir = ROOT / "skills"
    if not skills_dir.is_dir():
        errors.append("skills/: missing")
        return
    seen: set[str] = set()
    for child in sorted(skills_dir.iterdir()):
        if not child.is_dir():
            continue
        skill_md = child / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"skills/{child.name}/: no SKILL.md")
            continue
        text = skill_md.read_text()
        match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        if not match:
            errors.append(f"skills/{child.name}/SKILL.md: missing YAML frontmatter")
            continue
        front = match.group(1)
        name = re.search(r"^name:\s*(\S+)", front, re.MULTILINE)
        desc = re.search(r"^description:\s*(.+)", front, re.MULTILINE)
        if not name:
            errors.append(f"skills/{child.name}/SKILL.md: frontmatter needs 'name'")
        elif name.group(1) != child.name:
            errors.append(
                f"skills/{child.name}/SKILL.md: frontmatter name '{name.group(1)}' "
                f"does not match its directory"
            )
        elif name.group(1) in seen:
            errors.append(f"duplicate skill name: {name.group(1)}")
        else:
            seen.add(name.group(1))
        if not desc:
            errors.append(f"skills/{child.name}/SKILL.md: frontmatter needs 'description'")
        elif len(desc.group(1)) < 40:
            warnings.append(
                f"skills/{child.name}/SKILL.md: description is short; it is the only thing "
                f"the agent sees when deciding whether to load this skill"
            )
        for ref in re.findall(r"`references/([\w.\-]+)`", text):
            if not (child / "references" / ref).exists():
                errors.append(f"skills/{child.name}/SKILL.md: references/{ref} does not exist")
    if not seen:
        errors.append("skills/: no valid skills found")


def check_docs() -> None:
    for rel in ("README.md", "LICENSE", "CHANGELOG.md"):
        if not (ROOT / rel).exists():
            errors.append(f"{rel}: missing")


def main() -> int:
    loaded = check_manifests()
    check_mcp()
    check_skills()
    check_docs()

    for warning in warnings:
        print(f"warn: {warning}")
    for error in errors:
        print(f"error: {error}")

    if errors:
        print(f"\n{len(errors)} error(s)")
        return 1

    version = next(iter(loaded.values()), {}).get("version", "?")
    skills = sum(1 for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists())
    print(f"ok: v{version}, {len(loaded)} manifests, {skills} skills, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
