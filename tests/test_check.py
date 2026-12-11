import importlib.util
import json
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check", ROOT / "scripts" / "check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

RULES = "# Rules\n1. One.\n"
SKILL = "---\nname: demo\ndescription: Does a thing.\n---\nCall landware_site_context.\n"


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def png(size):
    return (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
            + struct.pack(">II", size, size) + b"\x08\x02\x00\x00\x00")


def good_tree(root):
    write(root, "plugin/LICENSE", "MIT License\n")
    (root / "plugin" / ".claude-plugin").mkdir(parents=True)
    (root / "plugin" / ".claude-plugin" / "icon.png").write_bytes(png(1024))
    write(root, "plugin/.claude-plugin/plugin.json", json.dumps({
        "name": "landware", "version": "0.1.0", "description": check.DESC,
        "author": {"name": "Landware"}, "homepage": check.HOME}))
    write(root, ".claude-plugin/marketplace.json", json.dumps({
        "name": "landware", "owner": {"name": "Landware"},
        "plugins": [{"name": "landware", "source": "./plugin"}]}))
    write(root, "plugin/.mcp.json", json.dumps({
        "mcpServers": {"landware": {"type": "http", "url": check.MCP_URL}}}))
    write(root, "shared/tools.json", json.dumps({"tools": [{"name": "landware_site_context"}]}))
    write(root, "shared/RULES.md", RULES)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.root = Path(self.dir)
        self.addCleanup(shutil.rmtree, self.dir)
        good_tree(self.root)

    def problems(self):
        return check.run(self.root)

    def assertFails(self, text):
        found = self.problems()
        self.assertTrue(any(text in line for line in found), found)

    def edit_json(self, rel, fn):
        path = self.root / rel
        data = json.loads(path.read_text())
        fn(data)
        path.write_text(json.dumps(data))

    def add_skill(self, text=SKILL, name="demo"):
        write(self.root, f"plugin/skills/{name}/SKILL.md", text)

    def test_license_and_icon(self):
        icon = self.root / "plugin" / ".claude-plugin" / "icon.png"
        for bad in (b"not a png at all, not a png at all", png(256)):
            icon.write_bytes(bad)
            self.assertFails("icon.png")
        icon.write_bytes(png(512))
        (self.root / "plugin" / "LICENSE").write_text("Apache License\n")
        self.assertFails("LICENSE")
        (self.root / "plugin" / "LICENSE").write_text("MIT License\n")
        self.assertEqual(self.problems(), [])

    def test_zero_skills_passes(self):
        self.assertEqual(self.problems(), [])

    def test_good_skill_passes(self):
        self.add_skill()
        write(self.root, "plugin/skills/demo/RULES.md", RULES)
        self.assertEqual(self.problems(), [])

    def test_plugin_fields(self):
        for key in ("name", "description", "homepage", "version"):
            self.setUp()
            self.edit_json("plugin/.claude-plugin/plugin.json", lambda d, k=key: d.update({k: "x"}))
            self.assertFails("plugin.json")
        self.edit_json("plugin/.claude-plugin/plugin.json", lambda d: d.update(author={"name": "x"}))
        self.assertFails("author.name")

    def test_plugin_json_unparseable(self):
        write(self.root, "plugin/.claude-plugin/plugin.json", "{")
        self.assertFails("plugin.json")

    def test_non_object_manifest_fails(self):
        for rel in ("plugin/.claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "plugin/.mcp.json",
                    "shared/tools.json"):
            self.setUp()
            write(self.root, rel, "null")
            self.assertFails(f"{Path(rel).name}: must be a JSON object")

    def test_marketplace_fields(self):
        self.edit_json(".claude-plugin/marketplace.json", lambda d: d.update(name="x"))
        self.assertFails("marketplace.json: name")
        self.setUp()
        self.edit_json(".claude-plugin/marketplace.json", lambda d: d.update(owner={"name": "x"}))
        self.assertFails("owner.name")
        self.setUp()
        self.edit_json(".claude-plugin/marketplace.json",
                       lambda d: d["plugins"][0].update(source="./other"))
        self.assertFails("source './plugin'")

    def test_mcp_url(self):
        self.edit_json("plugin/.mcp.json",
                       lambda d: d["mcpServers"]["landware"].update(url=check.MCP_URL + "/"))
        self.assertFails(".mcp.json")

    def test_skill_name_must_match_folder(self):
        self.add_skill(SKILL.replace("name: demo", "name: other"))
        self.assertFails("name must equal")

    def test_skill_frontmatter_missing(self):
        self.add_skill("no frontmatter\n")
        self.assertFails("frontmatter missing")

    def test_description_length(self):
        self.add_skill("---\nname: demo\ndescription:\n---\n")
        self.assertFails("description must be")
        self.add_skill(f"---\nname: demo\ndescription: {'a' * 1537}\n---\n")
        self.assertFails("description must be")
        self.add_skill(f"---\nname: demo\ndescription: {'a' * 1536}\n---\n")
        self.assertEqual(self.problems(), [])

    def test_folded_description(self):
        self.add_skill("---\nname: demo\ndescription: >\n  Line one\n  line two\n---\n")
        self.assertEqual(self.problems(), [])

    def test_skill_line_limit(self):
        self.add_skill(SKILL + "x\n" * 500)
        self.assertFails("over 500 lines")

    def test_unknown_tool_token(self):
        self.add_skill(SKILL + "Use landware_made_up.\n")
        self.assertFails("unknown tool landware_made_up")
        write(self.root, "plugin/skills/demo/notes.md", "landware_other_thing\n")
        self.assertFails("notes.md: unknown tool")

    def test_rules_copy_must_match(self):
        self.add_skill()
        write(self.root, "plugin/skills/demo/RULES.md", RULES + "extra\n")
        self.assertFails("RULES.md: not identical")

    def test_banned_strings(self):
        for text in ("Envelope", "kyledirse", "a@b.co.nz"):
            self.setUp()
            write(self.root, "shared/notes.md", f"see {text}\n")
            self.assertFails("shared/notes.md")

    def test_plugin_holds_no_script(self):
        write(self.root, "plugin/x.py", "x = 1\n")
        self.assertFails("no Python")
        write(self.root, "plugin/y.md", "see assets/icon.png\n")
        self.assertFails("y.md: plugin must hold no script")

    def test_readme_gets_no_exception(self):
        write(self.root, "README.md", "claude plugin marketplace add kyledirse-dev/x\n")
        self.assertFails("README.md")

    def test_repo_itself_passes(self):
        self.assertEqual(check.run(ROOT), [])


if __name__ == "__main__":
    unittest.main()
