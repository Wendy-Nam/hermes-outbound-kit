from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import src  # noqa: F401
import kit
import pack_update


class PackUpdateTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = self.root / "home"
        self.pack = self.root / "release"
        self.manifest = self.home / pack_update.MANIFEST

    def write(self, root, rel, value):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)

    def updates(self, **kwargs):
        return pack_update.update(self.home, pack=self.pack, **kwargs)

    def test_auto_selection_ignores_native_and_environment_without_kit_markers(self):
        dedicated = self.root / "dedicated"
        native = self.root / ".hermes"
        other = self.root / "custom"
        for path in (dedicated, native, other):
            path.mkdir()
        with patch.object(Path, "home", return_value=self.root), patch.dict(
                os.environ, {"HERMES_HOME": str(other)}), patch.object(
                pack_update.paths, "default_home", return_value=dedicated):
            self.assertEqual(pack_update.selected_home(None), dedicated)
            self.write(other, "outbound-profile.json", b"{}")
            self.write(other, "skills/outbound/SKILL.md", b"existing kit skill")
            self.assertEqual(pack_update.selected_home(None), other)
            self.write(dedicated, pack_update.MANIFEST, b"{}")
            self.assertEqual(pack_update.selected_home(None), other)
            with patch.dict(os.environ, {"HERMES_HOME": ""}):
                self.assertEqual(pack_update.selected_home(None), dedicated)

    def test_dry_run_is_read_only_and_cannot_scan_outside_pack(self):
        self.write(self.pack, "skills/outbound/SKILL.md", b"new skill")
        self.write(self.pack, ".env", b"ignore")
        report = self.updates(dry_run=True)
        self.assertEqual(report["installed"], ["skills/outbound/SKILL.md"])
        self.assertFalse(self.home.exists())

    def test_legacy_hash_backup_preserves_nonpack_files(self):
        relative = "presets/x.json"
        known = b"original\n"
        customized = "skills/custom/SKILL.md"
        untouched = [customized, ".env", "vault/notes.md", "outbound-profile.json",
                     "do-not-contact.txt", "sales-profile.json", "ats-targets.json"]
        self.write(self.pack, relative, b"new\n")
        self.write(self.pack, customized, b"new skill")
        self.write(self.home, relative, known.replace(b"\n", b"\r\n"))
        for path in untouched:
            self.write(self.home, path, b"user content")
        history = {"presets/x.json": [pack_update._digest(known)]}
        with patch.object(pack_update, "json", wraps=json) as json_api:
            json_api.loads.side_effect = lambda raw: history if '"presets/b2b-saas.json"' in str(raw) else json.loads(raw)
            result = self.updates()
        self.assertEqual(result["updated"], [relative])
        self.assertEqual(result["preserved"], [customized])
        self.assertEqual((self.home / relative).read_bytes(), b"new\n")
        self.assertEqual((Path(result["backup"]) / relative).read_bytes(), b"original\r\n")
        for path in untouched:
            self.assertEqual((self.home / path).read_bytes(), b"user content")

    def test_manifest_upgrade_then_idempotent_rerun(self):
        skill = "skills/outbound/SKILL.md"
        self.write(self.pack, skill, b"v1")
        self.assertEqual(self.updates()["installed"], [skill])
        self.write(self.pack, skill, b"v2")
        self.assertEqual(self.updates()["updated"], [skill])
        self.assertEqual(self.updates()["unchanged"], [skill])
        self.assertIsNone(self.updates()["backup"])
        self.write(self.home, skill, b"custom modification")
        self.write(self.pack, skill, b"v3")
        self.assertEqual(self.updates()["preserved"], [skill])
        self.assertEqual((self.home / skill).read_bytes(), b"custom modification")

    def test_failure_rolls_back_updated_and_added_files(self):
        a = "presets/a.json"
        b = "presets/b.json"
        c = "presets/c.json"
        self.write(self.pack, a, b"a1")
        self.updates()
        previous = self.manifest.read_bytes()
        self.write(self.pack, a, b"a2")
        self.write(self.pack, b, b"b1")
        self.write(self.pack, c, b"c1")
        replace = pack_update._replace

        def interrupted(home, relative, raw, mode):
            if relative == c:
                raise OSError("staging error")
            replace(home, relative, raw, mode)

        with patch.object(pack_update, "_replace", side_effect=interrupted):
            with self.assertRaisesRegex(OSError, "staging error"):
                self.updates()
        self.assertEqual(self.manifest.read_bytes(), previous)
        self.assertEqual((self.home / a).read_bytes(), b"a1")
        self.assertFalse((self.home / b).exists())
        self.assertFalse((self.home / c).exists())

    def test_destination_link_blocks_update_before_any_replacement(self):
        if not hasattr(Path, "symlink_to"):
            self.skipTest("symlinks unavailable")
        self.write(self.pack, "presets/a.json", b"new")
        sensitive = self.root / "document"
        sensitive.write_bytes(b"user document")
        linked = self.home / "presets/a.json"
        linked.parent.mkdir(parents=True)
        try:
            linked.symlink_to(sensitive)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        with self.assertRaisesRegex(ValueError, "링크"):
            self.updates()
        self.assertEqual(sensitive.read_bytes(), b"user document")

    def test_install_seeds_missing_vault_templates_only_on_first_install(self):
        brief = "vault/Inbox/Brief.md"
        custom_note = "vault/README.md"
        self.write(self.home, custom_note, b"custom user note")
        with redirect_stdout(StringIO()):
            kit.install({"product": "Example product"}, self.home)
        self.assertEqual((self.home / brief).read_bytes(), (kit.ROOT / "pack" / brief).read_bytes())
        self.assertEqual((self.home / custom_note).read_bytes(), b"custom user note")

        (self.home / brief).unlink()
        (self.home / pack_update.MANIFEST).unlink()  # Simulate an earlier version's home.
        with redirect_stdout(StringIO()):
            kit.install({"product": "Example product"}, self.home)
        self.assertFalse((self.home / brief).exists())
        self.assertEqual((self.home / custom_note).read_bytes(), b"custom user note")

    def test_configured_install_keeps_existing_profiles(self):
        seed = {"product": "Old product", "do_not_contact": ["Old Account"]}
        cfg = {"product": "New product", "do_not_contact": ["New Account"]}
        with redirect_stdout(StringIO()):
            kit.install(seed, self.home)
            first = {p.name: p.read_bytes() for p in self.home.iterdir() if p.is_file()}
            kit.install(cfg, self.home)
        self.assertEqual({p.name: p.read_bytes() for p in self.home.iterdir() if p.is_file()}, first)
