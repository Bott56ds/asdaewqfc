#!/usr/bin/env python3
"""Combine the two existing Fabric 26.2 client mods into one C-PVP Tweaks JAR.

The input JARs are intentionally retained as binary inputs because they contain
compiled Minecraft classes and their original mixin implementations. This
script replaces their separate Fabric metadata with one combined mod manifest.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBS = ROOT / "libs"
OUT = ROOT / "build" / "libs" / "c-pvp-tweaks-1.0.1+mc26.2.jar"
CLASSES_ROOT = ROOT / "build" / "classes" / "java" / "main"
COMPILED = CLASSES_ROOT / "com" / "bottmc" / "itemsize"
INPUTS = [
    LIBS / "pearlsize-1.0.0.jar",
    LIBS / "itemsize-1.0.0.jar",
]
METADATA = ROOT / "fabric.mod.json"
RESOURCES = ROOT / "src" / "main" / "resources"

# Redirect both original menu hotkeys to one shared screen. The original size
# classes and their rendering mixins are otherwise preserved byte-for-byte.
CLASS_REDIRECTS = {
    "com/bottmc/pearlsize/PearlSize.class": (
        "com/bottmc/pearlsize/PearlScreen",
        "com/bottmc/itemsize/UnifiedScreen",
    ),
    "com/bottmc/itemsize/ItemSize.class": (
        "com/bottmc/itemsize/SizeScreen",
        "com/bottmc/itemsize/UnifiedScreen",
    ),
}
NEW_CLASSES = [
    COMPILED / "UnifiedScreen.class",
    COMPILED / "UnifiedScreen$ScaleSlider.class",
]


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_input(path: Path, expected_id: str) -> None:
    if not path.is_file():
        fail(f"Missing input JAR: {path.relative_to(ROOT)}")
    try:
        with zipfile.ZipFile(path, "r") as jar:
            info = json.loads(jar.read("fabric.mod.json"))
            if info.get("id") != expected_id:
                fail(f"{path.name} has unexpected mod id {info.get('id')!r}")
            if info.get("depends", {}).get("minecraft") != "~26.2":
                fail(f"{path.name} is not marked for Minecraft ~26.2")
            if "META-INF/MANIFEST.MF" not in jar.namelist():
                fail(f"{path.name} is missing its manifest")
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as exc:
        fail(f"Cannot validate {path.name}: {exc}")


def redirect_class_reference(data: bytes, old_name: str, new_name: str, class_path: str) -> bytes:
    """Replace one CONSTANT_Utf8 class name without changing bytecode logic."""
    old_bytes = old_name.encode("utf-8")
    new_bytes = new_name.encode("utf-8")
    if len(old_bytes) > 65535 or len(new_bytes) > 65535:
        fail(f"Class name is too long while patching {class_path}")
    old_entry = len(old_bytes).to_bytes(2, "big") + old_bytes
    new_entry = len(new_bytes).to_bytes(2, "big") + new_bytes
    count = data.count(old_entry)
    if count != 1:
        fail(f"Expected one constant-pool reference to {old_name!r} in {class_path}, found {count}")
    return data.replace(old_entry, new_entry, 1)


def main() -> None:
    validate_input(INPUTS[0], "pearlsize")
    validate_input(INPUTS[1], "itemsize")

    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen: dict[str, str] = {}
    written = 0

    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as output:
        # Insert the single new Fabric metadata file first.
        output.writestr("fabric.mod.json", json.dumps(metadata, indent=2) + "\n")
        written += 1

        for input_path in INPUTS:
            with zipfile.ZipFile(input_path, "r") as source:
                for info in source.infolist():
                    name = info.filename
                    if info.is_dir():
                        continue
                    # The old per-mod metadata and manifests must not survive
                    # in the combined archive. Drop signature records too,
                    # because any old signatures are invalid after repacking.
                    upper = name.upper()
                    if name == "fabric.mod.json" or name == "META-INF/MANIFEST.MF":
                        continue
                    if upper.startswith("META-INF/") and upper.endswith((".SF", ".RSA", ".DSA", ".EC")):
                        continue
                    if name in seen:
                        fail(
                            f"File collision for {name!r} in {input_path.name} "
                            f"and {seen[name]}; refusing to silently overwrite it"
                        )
                    seen[name] = input_path.name
                    resource_override = RESOURCES / name
                    payload = resource_override.read_bytes() if resource_override.is_file() else source.read(name)
                    redirect = CLASS_REDIRECTS.get(name)
                    if redirect is not None:
                        payload = redirect_class_reference(payload, redirect[0], redirect[1], name)
                    output.writestr(name, payload)
                    written += 1

        # Include the source-built unified UI class and its slider implementation.
        for class_file in NEW_CLASSES:
            if not class_file.is_file():
                fail(f"Missing compiled unified-menu class: {class_file.relative_to(ROOT)}. Run Gradle compileJava first.")
            archive_name = class_file.relative_to(CLASSES_ROOT).as_posix()
            # The relative path above starts at build/classes/java/main.
            if archive_name in seen:
                fail(f"File collision for generated class {archive_name!r}")
            seen[archive_name] = "generated unified screen"
            output.writestr(archive_name, class_file.read_bytes())
            written += 1

        # Add any new resource files supplied by this source project.
        if RESOURCES.is_dir():
            for resource_file in sorted(path for path in RESOURCES.rglob("*") if path.is_file()):
                archive_name = resource_file.relative_to(RESOURCES).as_posix()
                if archive_name in seen:
                    continue
                seen[archive_name] = "source resources"
                output.writestr(archive_name, resource_file.read_bytes())
                written += 1

        # A fresh manifest identifies the combined artifact; it is not signed.
        output.writestr(
            "META-INF/MANIFEST.MF",
            "Manifest-Version: 1.0\r\n"
            "Implementation-Title: C-PVP Tweaks\r\n"
            "Implementation-Version: 1.0.1+mc26.2\r\n\r\n"
        )
        written += 1

    # Re-open and verify the output before reporting success.
    with zipfile.ZipFile(OUT, "r") as result:
        names = set(result.namelist())
        required = {
            "fabric.mod.json",
            "pearlsize.mixins.json",
            "itemsize.mixins.json",
            "com/bottmc/pearlsize/PearlSize.class",
            "com/bottmc/itemsize/ItemSize.class",
            "com/bottmc/itemsize/UnifiedScreen.class",
            "com/bottmc/itemsize/UnifiedScreen$ScaleSlider.class",
        }
        missing = sorted(required - names)
        if missing:
            fail("Output verification failed; missing: " + ", ".join(missing))
        final_metadata = json.loads(result.read("fabric.mod.json"))
        if final_metadata.get("id") != "cpvptweaks":
            fail("Output Fabric metadata did not contain the combined mod id")
        if final_metadata.get("version") != "1.0.1":
            fail("Output metadata version must be 1.0.1")

    print(f"Built: {OUT.relative_to(ROOT)}")
    print(f"Archive entries written: {written}")
    print("Minecraft: 26.2 | Fabric | Java 25+")
    print("Menu: unified C-PVP Tweaks screen (both original hotkeys open it)")


if __name__ == "__main__":
    main()
