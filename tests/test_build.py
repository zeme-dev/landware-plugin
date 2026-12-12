import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import build

ROOT = build.ROOT


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.directory)
        self.dist = self.directory / "dist"
        self.assertEqual(build.build(self.dist), [])

    def archive(self, name):
        with zipfile.ZipFile(self.dist / name) as opened:
            return {entry: opened.read(entry) for entry in opened.namelist()}

    def test_archives_match_source(self):
        self.assertEqual(build.check(self.dist), [])
        claude = self.archive("claude.zip")
        expected = {path.relative_to(ROOT / "plugin").as_posix(): path.read_bytes()
                    for path in build.files(ROOT / "plugin")}
        self.assertEqual(claude, expected)
        openai = self.archive("openai.zip")
        self.assertEqual(openai["assets/icon.png"], (ROOT / "shared/icon-light.png").read_bytes())
        self.assertEqual(openai["assets/icon-dark.png"], expected[".claude-plugin/icon.png"])
        self.assertNotIn(".mcp.json", openai)
        self.assertNotIn("mcp.json", openai)
        for skill in ("flood-desktop", "layer-query", "servicing-report", "site-summary"):
            for file in ("SKILL.md", "RULES.md"):
                self.assertEqual(openai[f"skills/{skill}/{file}"], expected[f"skills/{skill}/{file}"])

    def test_openai_metadata(self):
        archive = self.archive("openai.zip")
        manifest = json.loads(archive["plugin.json"])
        self.assertEqual(manifest["$schema"], build.SCHEMA)
        settings = manifest["extensions"]["com.openai"]
        self.assertEqual(settings["apps"], "./.app.json")
        ui = settings["interface"]
        self.assertEqual(ui["displayName"], "Landware")
        for key in ("logo", "composerIcon"):
            self.assertEqual(ui[key], "./assets/icon.png")
            self.assertEqual(ui[key + "Dark"], "./assets/icon-dark.png")
        self.assertEqual(json.loads(archive[".app.json"]), build.APP)
        compat = json.loads(archive[".codex-plugin/plugin.json"])
        self.assertEqual(compat["interface"], ui)
        self.assertEqual((compat["skills"], compat["apps"]), ("./skills/", "./.app.json"))

    def test_missing_and_damaged_outputs_fail(self):
        (self.dist / "claude.zip").unlink()
        self.assertTrue(build.check(self.dist))

        (self.dist / "openai.zip").write_bytes(b"damaged")
        self.assertTrue(any("openai.zip" in line for line in build.check(self.dist)))

    def test_missing_components_fail(self):
        for name, manifest, logo, connector in (
            ("claude.zip", ".claude-plugin/plugin.json", ".claude-plugin/icon.png", ".mcp.json"),
            ("openai.zip", "plugin.json", "assets/icon.png", ".app.json"),
        ):
            original = self.archive(name)
            for missing in (manifest, logo, connector, "skills/layer-query/SKILL.md", "skills/site-summary/RULES.md"):
                with self.subTest(name=name, missing=missing):
                    with zipfile.ZipFile(self.dist / name, "w") as archive:
                        for path, data in original.items():
                            if path != missing:
                                archive.writestr(path, data)
                    self.assertTrue(any(name in line for line in build.check(self.dist)))
            self.assertEqual(build.build(self.dist), [])


if __name__ == "__main__":
    unittest.main()
