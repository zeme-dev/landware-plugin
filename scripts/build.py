#!/usr/bin/env python3
"""Build and validate the Claude and OpenAI Landware plugin archives."""
import argparse
import json
import sys
import tempfile
import zipfile
from pathlib import Path

if __package__:
    from . import check as source_check
else:
    import check as source_check

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugin"
DIST = ROOT / "dist"
# ChatGPT requires the existing private plugin name and a separate version.
REGISTRATION = "6b1c9772e4948191b7b93a720d7468d7"
NAME = f"dev-{REGISTRATION}"
VERSION = "1.1.6"
APP = {"apps": {"landware": {"id": f"asdk_app_{REGISTRATION}", "required": True}}}
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
JUNK = {".DS_Store", "__pycache__"}
SKILLS = ("flood-desktop", "layer-query", "servicing-report", "site-summary")


def files(root):
    return sorted(path for path in root.rglob("*")
                  if path.is_file() and not JUNK.intersection(path.relative_to(root).parts))


def source_manifest(root):
    return json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def json_bytes(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"


def add(archive, name, data):
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.external_attr = 0o100644 << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, data)


def packages(root):
    claude = {path.relative_to(root).as_posix(): path.read_bytes() for path in files(root)}
    source = source_manifest(root)
    identity = {"name": NAME, "version": VERSION, "description": source["description"]}
    settings = {
        "apps": "./.app.json",
        "interface": {
            "displayName": "Landware",
            "shortDescription": source["description"],
            "composerIcon": "./assets/icon.png",
            "composerIconDark": "./assets/icon-dark.png",
            "logo": "./assets/icon.png",
            "logoDark": "./assets/icon-dark.png",
        },
    }
    manifest = {"$schema": SCHEMA, **identity, "extensions": {"com.openai": settings}}
    compat = {**identity, "skills": "./skills/", **settings}
    openai = {
        "plugin.json": json_bytes(manifest),
        ".codex-plugin/plugin.json": json_bytes(compat),
        ".app.json": json_bytes(APP),
        "assets/icon.png": (root.parent / "shared/icon-light.png").read_bytes(),
        "assets/icon-dark.png": claude[".claude-plugin/icon.png"],
        "LICENSE": claude["LICENSE"],
    }
    openai.update((name, data) for name, data in claude.items() if name.startswith("skills/"))
    return {"claude.zip": claude, "openai.zip": openai}


def validate_source(root):
    problems = source_check.run(root.parent)
    if problems:
        return problems
    if source_manifest(root).get("icon") != "./.claude-plugin/icon.png":
        problems.append("Claude manifest icon differs")
    light = root.parent / "shared/icon-light.png"
    if not light.is_file() or not light.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        problems.append("Missing or invalid light icon")
    for skill in SKILLS:
        for filename in ("SKILL.md", "RULES.md"):
            path = root / "skills" / skill / filename
            if not path.is_file() or not path.stat().st_size:
                problems.append(f"Missing {skill}/{filename}")
    return problems


def check_archives(dist, expected):
    problems = []
    for name, entries in expected.items():
        try:
            with zipfile.ZipFile(dist / name) as archive:
                if sorted(archive.namelist()) != sorted(entries):
                    problems.append(f"{name}: missing, duplicate or unexpected files")
                    continue
                for path, data in entries.items():
                    if archive.read(path) != data:
                        problems.append(f"{name}: {path} differs")
        except (OSError, zipfile.BadZipFile):
            problems.append(f"{name}: missing or damaged")
    return problems


def check(dist=DIST, root=PLUGIN):
    return validate_source(root) or check_archives(dist, packages(root))


def build(dist=DIST, root=PLUGIN):
    problems = validate_source(root)
    if problems:
        return problems
    outputs = packages(root)
    dist.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as directory:
        temp = Path(directory)
        for name, entries in outputs.items():
            with zipfile.ZipFile(temp / name, "w") as archive:
                for path, data in entries.items():
                    add(archive, path, data)
        problems = check_archives(temp, outputs)
        if not problems:
            for name in outputs:
                (temp / name).replace(dist / name)
        return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    problems = check() if args.check else build()
    for problem in problems:
        print(problem)
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
