#!/usr/bin/env python3

from __future__ import annotations

import pathlib
import tempfile
import unittest

import check_ufc_help


ROOT = pathlib.Path(__file__).resolve().parents[1]


class CheckUfcHelpTests(unittest.TestCase):
    def test_current_tree_passes(self) -> None:
        self.assertEqual(check_ufc_help.run_checks(ROOT), [])

    def test_rejects_cyrillic_app_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._copy_minimal_tree(root)
            config = root / "libs/hbb_common/src/config.rs"
            config.write_text(
                config.read_text(encoding="utf-8").replace(
                    'RwLock::new("UFC-Pomoshch".to_owned())',
                    'RwLock::new("UFC Помощь".to_owned())',
                ),
                encoding="utf-8",
            )
            errors = check_ufc_help.run_checks(root)
            self.assertTrue(any("APP_NAME" in error for error in errors), errors)

    def test_rejects_public_rendezvous_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._copy_minimal_tree(root)
            config = root / "libs/hbb_common/src/config.rs"
            config.write_text(
                config.read_text(encoding="utf-8").replace(
                    'pub const RENDEZVOUS_SERVERS: &[&str] = &["help.ufcautodiag.com"];',
                    'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
                ),
                encoding="utf-8",
            )
            errors = check_ufc_help.run_checks(root)
            self.assertTrue(any("RENDEZVOUS_SERVERS" in error or "rs-ny.rustdesk.com" in error for error in errors), errors)

    def test_rejects_release_publish_on_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._copy_minimal_tree(root)
            tag = root / ".github/workflows/flutter-tag.yml"
            tag.write_text(
                tag.read_text(encoding="utf-8").replace(
                    "publish-release: ${{ github.event_name == 'workflow_dispatch' }}",
                    "publish-release: true",
                ),
                encoding="utf-8",
            )
            errors = check_ufc_help.run_checks(root)
            self.assertTrue(any("must not republish" in error for error in errors), errors)

    def _copy_minimal_tree(self, root: pathlib.Path) -> None:
        relatives = [
            "libs/hbb_common/src/config.rs",
            "flutter/windows/CMakeLists.txt",
            "flutter/windows/runner/Runner.rc",
            "flutter/windows/runner/main.cpp",
            "Cargo.toml",
            "libs/portable/Cargo.toml",
            "build.py",
            ".github/workflows/flutter-build.yml",
            ".github/workflows/flutter-tag.yml",
            "res/icon.ico",
            "res/icon.png",
            "res/tray-icon.ico",
            "flutter/assets/icon.ico",
            "flutter/assets/icon.png",
            "flutter/windows/runner/resources/app_icon.ico",
        ]
        for relative in relatives:
            source = ROOT / relative
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())


if __name__ == "__main__":
    unittest.main()
