#!/usr/bin/env python3
"""Validate the Dead Simple Email plugin repo before publishing.

Checks manifests across every host, that declared paths resolve, that skill
frontmatter is well formed, that the two MCP configs declare the same servers,
and that versions are in step. Exits non-zero on any error.

Two MCP files, two formats, on purpose:
  mcp.json   portable Agent Plugins format (ChatGPT, dots, Codex). The root
             plugin.json may not name a path, so this location and its
             "streamable-http" type are fixed by the spec.
  .mcp.json  "type": "http", read by Claude Code (auto-discovered) and by the
             Cursor, Codex-overlay and Open Plugins manifests, which declare it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MANIFESTS = {
    "portable": "plugin.json",
    "cursor": ".cursor-plugin/plugin.json",
    "claude": ".claude-plugin/plugin.json",
    "codex": ".codex-plugin/plugin.json",
    "open": ".plugin/plugin.json",
}
PORTABLE_MCP = "mcp.json"
HOST_MCP = ".mcp.json"
REQUIRED_FIELDS = ["name", "version", "description", "author", "license"]

# agent-plugins.org/schemas/1.0.0: both documents are additionalProperties: false.
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
PLUGIN_KEYS = {"$schema", "name", "version", "description", "author", "homepage",
               "repository", "license", "keywords", "extensions"}
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
PORTABLE_SERVER_KEYS = {
    "streamable-http": {"type", "url", "headers"},
    "sse": {"type", "url", "headers"},
    "stdio": {"type", "command", "args", "env", "cwd"},
}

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
        if host == "portable":
            check_portable(rel, data)
            interface = (data.get("extensions") or {}).get("com.openai", {}).get("interface", {})
        for key in ("logo", "composerIcon"):
            if isinstance(interface.get(key), str):
                check_path(rel, f"interface.{key}", interface[key])
        for i, shot in enumerate(interface.get("screenshots") or []):
            check_path(rel, f"interface.screenshots[{i}]", shot)

    names = {h: d.get("name") for h, d in loaded.items()}
    if len(set(names.values())) > 1:
        errors.append(f"manifest names disagree: {names}")
    versions = {h: d.get("version") for h, d in loaded.items()}
    if len(set(versions.values())) > 1:
        errors.append(f"manifest versions disagree: {versions}")
    return loaded


def check_portable(rel: str, data: dict) -> None:
    """The root manifest ChatGPT reads. Unknown keys fail its schema outright."""
    if data.get("$schema") != PLUGIN_SCHEMA:
        errors.append(f"{rel}: $schema must be {PLUGIN_SCHEMA}")
    extra = set(data) - PLUGIN_KEYS
    if extra:
        errors.append(f"{rel}: keys not allowed by the Agent Plugins schema: {sorted(extra)} "
                      f"(skills and MCP are discovered from skills/ and mcp.json; host-specific "
                      f"settings go under extensions)")
    if not re.match(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$", data.get("name", "")):
        errors.append(f"{rel}: name must be lowercase kebab-case")
    author = data.get("author")
    if isinstance(author, dict) and set(author) - {"name", "email", "url"}:
        errors.append(f"{rel}: author allows only name, email, url")
    interface = (data.get("extensions") or {}).get("com.openai", {}).get("interface")
    if not isinstance(interface, dict):
        errors.append(f"{rel}: extensions.com.openai.interface is missing")
        return
    for key in ("displayName", "shortDescription", "longDescription", "developerName",
                "category", "websiteURL", "privacyPolicyURL", "termsOfServiceURL"):
        if not interface.get(key):
            errors.append(f"{rel}: extensions.com.openai.interface.{key} is required")
    if len(interface.get("shortDescription", "")) > 30:
        warnings.append(f"{rel}: shortDescription is over 30 characters; the OpenAI directory "
                        f"subtitle field caps at 30")
    for key in ("logo", "composerIcon"):
        if str(interface.get(key, "")).endswith(".svg"):
            warnings.append(f"{rel}: interface.{key} is an SVG; ChatGPT expects a PNG")
    if (data.get("extensions") or {}).get("com.openai", {}).get("apps"):
        check_path(rel, "extensions.com.openai.apps", data["extensions"]["com.openai"]["apps"])


def check_path(manifest: str, key: str, value: str) -> None:
    if value.startswith("/") or ".." in value:
        errors.append(f"{manifest}: {key} must be relative and inside the plugin ({value})")
        return
    if not (ROOT / value.lstrip("./")).exists():
        errors.append(f"{manifest}: {key} points at a missing path ({value})")


def _check_servers(rel: str, servers: dict) -> None:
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


def check_mcp() -> None:
    portable = load(PORTABLE_MCP)
    host = load(HOST_MCP)
    if portable is not None:
        if portable.get("$schema") != MCP_SCHEMA:
            errors.append(f"{PORTABLE_MCP}: $schema must be {MCP_SCHEMA}")
        extra = set(portable) - {"$schema", "mcpServers"}
        if extra:
            errors.append(f"{PORTABLE_MCP}: keys not allowed by the schema: {sorted(extra)}")
        servers = portable.get("mcpServers", {})
        _check_servers(PORTABLE_MCP, servers)
        for name, cfg in servers.items():
            allowed = PORTABLE_SERVER_KEYS.get(cfg.get("type"))
            if allowed is None:
                errors.append(f"{PORTABLE_MCP}: server '{name}' type must be one of "
                              f"{sorted(PORTABLE_SERVER_KEYS)} (not \"{cfg.get('type')}\")")
            elif set(cfg) - allowed:
                errors.append(f"{PORTABLE_MCP}: server '{name}' has keys the schema rejects: "
                              f"{sorted(set(cfg) - allowed)}")
    if host is not None:
        servers = host.get("mcpServers", {})
        _check_servers(HOST_MCP, servers)
        for name, cfg in servers.items():
            if cfg.get("type") != "http":
                errors.append(f"{HOST_MCP}: server '{name}' should be \"type\": \"http\" "
                              f"(Claude Code and Cursor)")
    if portable is not None and host is not None:
        a = {n: c.get("url") for n, c in portable.get("mcpServers", {}).items()}
        b = {n: c.get("url") for n, c in host.get("mcpServers", {}).items()}
        if a != b:
            errors.append(f"{PORTABLE_MCP} and {HOST_MCP} declare different servers: {a} vs {b}")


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
