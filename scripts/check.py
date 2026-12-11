#!/usr/bin/env python3
"""Check the Landware plugin tree. One line per problem; exit 1 if any."""
import json
import re
import struct
import sys
from pathlib import Path

MCP_URL = "https://www.landware.co.nz/mcp"
DESC = "New Zealand property, council and GIS data, with skills that write site assessments."
HOME = "https://www.landware.co.nz"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
TOOL_TOKEN = re.compile(r"landware_[a-z_]+")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
BANNED = ("Envelope", "kyledirse")
SKIP_ANYWHERE = {".git", "__pycache__", "review-artifacts"}
SKIP_TOP = {"scripts", "tests"}
MAX_DESC, MAX_LINES = 1536, 500
MIN_ICON = 512
BLOCK = {">", ">-", "|", "|-"}


def load(path, problems):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problems.append(f"{path.name}: cannot read as JSON ({exc.__class__.__name__})")
        return None
    if not isinstance(data, dict):
        problems.append(f"{path.name}: must be a JSON object")
        return None
    return data


def get(obj, *keys):
    for key in keys:
        obj = obj.get(key) if isinstance(obj, dict) else None
    return obj


def check_manifests(root, problems):
    plugin = load(root / "plugin" / ".claude-plugin" / "plugin.json", problems)
    if plugin is not None:
        for label, got, want in (
            ("name", get(plugin, "name"), "landware"),
            ("description", get(plugin, "description"), DESC),
            ("author.name", get(plugin, "author", "name"), "Landware"),
            ("homepage", get(plugin, "homepage"), HOME),
        ):
            if got != want:
                problems.append(f"plugin.json: {label} must be {want!r}, got {got!r}")
        if not SEMVER.match(str(get(plugin, "version"))):
            problems.append("plugin.json: version must be x.y.z")
    market = load(root / ".claude-plugin" / "marketplace.json", problems)
    if market is not None:
        if get(market, "name") != "landware":
            problems.append("marketplace.json: name must be 'landware'")
        if get(market, "owner", "name") != "Landware":
            problems.append("marketplace.json: owner.name must be 'Landware'")
        plugins = get(market, "plugins")
        ok = (
            isinstance(plugins, list)
            and len(plugins) == 1
            and get(plugins[0], "name") == "landware"
            and get(plugins[0], "source") == "./plugin"
        )
        if not ok:
            problems.append("marketplace.json: plugins must be one 'landware' with source './plugin'")
    mcp = load(root / "plugin" / ".mcp.json", problems)
    if mcp is not None:
        server = get(mcp, "mcpServers", "landware")
        if get(server, "url") != MCP_URL:
            problems.append(f".mcp.json: landware url must be exactly {MCP_URL}")
        if get(server, "type") != "http":
            problems.append(".mcp.json: landware type must be 'http'")


def check_assets(root, problems):
    lic = root / "plugin" / "LICENSE"
    if not lic.is_file() or "MIT License" not in lic.read_text(encoding="utf-8", errors="replace"):
        problems.append("LICENSE: missing or not the MIT License")
    head = b""
    icon = root / "plugin" / ".claude-plugin" / "icon.png"
    if icon.is_file():
        head = icon.read_bytes()[:24]
    wide, high = struct.unpack(">II", head[16:24]) if len(head) == 24 else (0, 0)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or min(wide, high) < MIN_ICON or wide != high:
        problems.append(f"plugin/.claude-plugin/icon.png: must be a square PNG of at least {MIN_ICON} px")


def frontmatter(text):
    """Top-level keys of a leading --- block; indented lines continue the key above."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    keys, last = {}, None
    for line in lines[1:]:
        if line.strip() == "---":
            return {k: " ".join(v[1:] if v[0] in BLOCK else v).strip() for k, v in keys.items()}
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m and not line[0].isspace():
            last = m.group(1)
            keys[last] = [m.group(2)]
        elif last and line.strip():
            keys[last].append(line.strip())
    return None


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def check_skills(root, names, problems):
    skills = root / "plugin" / "skills"
    if not skills.is_dir():
        return
    rules = root / "shared" / "RULES.md"
    shared = rules.read_bytes() if rules.is_file() else None
    for folder in sorted(p for p in skills.iterdir() if p.is_dir()):
        tag = f"plugin/skills/{folder.name}"
        md = folder / "SKILL.md"
        if not md.is_file():
            problems.append(f"{tag}: SKILL.md missing")
        else:
            text = md.read_text(encoding="utf-8")
            meta = frontmatter(text)
            if meta is None:
                problems.append(f"{tag}/SKILL.md: YAML frontmatter missing")
            else:
                if unquote(meta.get("name", "")) != folder.name:
                    problems.append(f"{tag}/SKILL.md: name must equal the folder name")
                desc = unquote(meta.get("description", "")).strip()
                if not 1 <= len(desc) <= MAX_DESC:
                    problems.append(f"{tag}/SKILL.md: description must be 1 to {MAX_DESC} characters")
            if len(text.split("\n")) > MAX_LINES:
                problems.append(f"{tag}/SKILL.md: over {MAX_LINES} lines")
        copy = folder / "RULES.md"
        if copy.is_file() and (shared is None or copy.read_bytes() != shared):
            problems.append(f"{tag}/RULES.md: not identical to shared/RULES.md")
    for path in sorted(p for p in skills.rglob("*") if p.is_file()):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for token in sorted(set(TOOL_TOKEN.findall(text)) - names):
            problems.append(f"{path.relative_to(root)}: unknown tool {token}")


def check_banned(root, problems):
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root)
        if SKIP_ANYWHERE & set(rel.parts) or rel.parts[0] in SKIP_TOP:
            continue
        if rel.parts[0] == "plugin" and rel.suffix == ".py":
            problems.append(f"{rel}: plugin must hold no Python")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if rel.parts[0] == "plugin" and (text.startswith("#!") or "assets/icon.png" in text):
            problems.append(f"{rel}: plugin must hold no script or assets path")
        for word in BANNED:
            if word in text:
                problems.append(f"{rel}: contains {word!r}")
        if EMAIL.search(text):
            problems.append(f"{rel}: contains an email address")


def run(root):
    root = Path(root)
    problems = []
    check_manifests(root, problems)
    check_assets(root, problems)
    tools = load(root / "shared" / "tools.json", problems)
    names = {t.get("name") for t in get(tools, "tools") or [] if isinstance(t, dict)}
    check_skills(root, names, problems)
    check_banned(root, problems)
    return problems


if __name__ == "__main__":
    found = run(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    for line in found:
        print(line)
    sys.exit(1 if found else 0)
