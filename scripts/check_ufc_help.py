#!/usr/bin/env python3
"""Validate UFC Помощь branding, self-hosted defaults, and packaging inputs.

The check is intentionally source-only: it does not compile the client and it
does not print or require any server private key.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

PUBLIC_KEY = "nuZhEWl9vQvHGJ4CJKlEFXOSZPzpg2GbIduP9n3S91U="
ID_SERVER = "help.ufcautodiag.com"
APP_NAME = "UFC-Pomoshch"
DISPLAY_NAME = "UFC Помощь"
FORBIDDEN = (
    "rs-ny.rustdesk.com",
    "rs-sg.rustdesk.com",
    "rs-cn.rustdesk.com",
    "rs-eu.rustdesk.com",
    "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=",
)
INSTALL_NAME_RE = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9_-]*$")


class CheckError(Exception):
    pass


def read(root: pathlib.Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        raise CheckError(f"missing file: {relative}")
    return path.read_text(encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def check_config(root: pathlib.Path) -> None:
    text = read(root, "libs/hbb_common/src/config.rs")
    require(
        f'RwLock::new("{APP_NAME}".to_owned())' in text,
        f"APP_NAME must be {APP_NAME} so Windows install, service, and MSI paths match",
    )
    require(
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{ID_SERVER}"];' in text,
        f"RENDEZVOUS_SERVERS must be [{ID_SERVER}]",
    )
    require(
        f'pub const RS_PUB_KEY: &str = "{PUBLIC_KEY}";' in text,
        "RS_PUB_KEY does not match the UFC public key",
    )
    require(
        f'pub const DEFAULT_RELAY_SERVER: &str = "{ID_SERVER}";' in text,
        f"DEFAULT_RELAY_SERVER must be {ID_SERVER}",
    )
    defaults = "\n".join(
        line
        for line in text.splitlines()
        if "RENDEZVOUS_SERVERS" in line or "RS_PUB_KEY" in line or "DEFAULT_RELAY_SERVER" in line
    )
    for item in FORBIDDEN:
        require(item not in defaults, f"public RustDesk default is still present in config.rs: {item}")
    require(INSTALL_NAME_RE.fullmatch(APP_NAME) is not None, "APP_NAME is not install-safe")
    require(
        'RwLock::new("UFC Помощь"' not in text,
        "APP_NAME must stay ASCII; keep the Russian title in FileDescription",
    )


def check_windows_branding(root: pathlib.Path) -> None:
    cmake = read(root, "flutter/windows/CMakeLists.txt")
    require(f'set(BINARY_NAME "{APP_NAME}")' in cmake, "CMake BINARY_NAME must be UFC-Pomoshch")

    runner_rc = read(root, "flutter/windows/runner/Runner.rc")
    require(f'VALUE "FileDescription", "{DISPLAY_NAME}"' in runner_rc, "Runner.rc FileDescription must stay UFC Помощь")
    require(f'VALUE "OriginalFilename", "{APP_NAME}.exe"' in runner_rc, "Runner.rc OriginalFilename mismatch")
    require(f'VALUE "ProductName", "{APP_NAME}"' in runner_rc, "Runner.rc ProductName mismatch")

    main_cpp = read(root, "flutter/windows/runner/main.cpp")
    require(f'std::wstring app_name = L"{APP_NAME}";' in main_cpp, "main.cpp fallback app name mismatch")

    cargo = read(root, "Cargo.toml")
    require(f'ProductName = "{APP_NAME}"' in cargo, "Cargo.toml ProductName mismatch")
    require(f'FileDescription = "{DISPLAY_NAME}"' in cargo, "Cargo.toml FileDescription mismatch")
    require(f'OriginalFilename = "{APP_NAME}.exe"' in cargo, "Cargo.toml OriginalFilename mismatch")

    portable = read(root, "libs/portable/Cargo.toml")
    require(f'ProductName = "{APP_NAME}"' in portable, "portable packer ProductName must be UFC-Pomoshch")
    require(f'FileDescription = "{DISPLAY_NAME}"' in portable, "portable packer FileDescription must be UFC Помощь")
    require('ProductName = "RustDesk"' not in portable, "portable packer still identifies as RustDesk")


def check_build_script(root: pathlib.Path) -> None:
    text = read(root, "build.py")
    require(
        f"../../{{flutter_build_dir_2}}/{APP_NAME}.exe" in text
        or f"{APP_NAME}.exe" in text,
        "build.py portable pack step must start UFC-Pomoshch.exe",
    )
    require("rustdesk.exe" not in text.split("def build_flutter_windows", 1)[-1].split("def main", 1)[0]
            or f"{APP_NAME}.exe" in text,
            "Windows Flutter pack path still points at rustdesk.exe")


def check_workflow(root: pathlib.Path) -> None:
    build = read(root, ".github/workflows/flutter-build.yml")
    tag = read(root, ".github/workflows/flutter-tag.yml")
    require(ID_SERVER in build, "Windows workflow must verify the embedded ID server")
    require(PUBLIC_KEY in build, "Windows workflow must verify the embedded public key")
    for item in FORBIDDEN:
        require(item in build, f"Windows workflow must forbid leftover public default {item}")
    require("--app-name UFC-Pomoshch" in build, "MSI preprocess must use --app-name UFC-Pomoshch")
    require("UFC-Pomoshch.exe" in build, "workflow must pack UFC-Pomoshch.exe")
    require("ENGINE_SHA256:" in build, "Flutter engine download must be checksum-pinned")
    require("USBMMIDD_SHA256:" in build, "usbmmidd download must be checksum-pinned")
    require("PRINTER_DRIVER_SHA256:" in build, "printer driver download must be checksum-pinned")
    require("publish-release:" in build, "release publishing must be an explicit workflow input")
    require("target_commitish:" in build, "published release must point at the built commit")
    require(
        "publish-release: ${{ github.event_name == 'workflow_dispatch' }}" in tag,
        "a push to ufc-help must not republish the GitHub release",
    )
    require("workflow_dispatch:" in tag, "maintainers must still be able to publish from workflow_dispatch")


def check_assets(root: pathlib.Path) -> None:
    for relative in (
        "res/icon.ico",
        "res/icon.png",
        "res/tray-icon.ico",
        "flutter/assets/icon.ico",
        "flutter/assets/icon.png",
        "flutter/windows/runner/resources/app_icon.ico",
    ):
        path = root / relative
        require(path.is_file() and path.stat().st_size > 0, f"missing branding asset: {relative}")


def run_checks(root: pathlib.Path) -> list[str]:
    checks = (
        check_config,
        check_windows_branding,
        check_build_script,
        check_workflow,
        check_assets,
    )
    errors: list[str] = []
    for check in checks:
        try:
            check(root)
        except CheckError as err:
            errors.append(str(err))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(pathlib.Path(__file__).resolve().parents[1]),
        help="repository root",
    )
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)
    errors = run_checks(root)
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("UFC Помощь source checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
