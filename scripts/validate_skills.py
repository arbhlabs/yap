#!/usr/bin/env python3
"""Validate Yap's skill packs, manifest, and SKILL.md frontmatter.

Exit code 0 when every skill, pack, version and frontmatter field is valid.
Run by CI, by `yap check`, and by `yap sync` before every commit.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.]+)?$")
SKILL_FILE = "SKILL.md"


class ValidationError(Exception):
    pass


def load_json(path: pathlib.Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValidationError(f"missing {path.name}") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"{path.name} must contain a JSON object")
    return data


def read_frontmatter(path: pathlib.Path) -> dict[str, str]:
    """Read a small YAML subset: scalar `key: value` and `>-` folded blocks."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValidationError(f"{path.name} must start with a --- frontmatter block")
    lines = text.splitlines()
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValidationError(f"{path.name} frontmatter has no closing ---") from exc
    data: dict[str, str] = {}
    key: str | None = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[:1].isspace():
            if key:
                data[key] = (data[key] + " " + line.strip()).strip()
            continue
        if ":" not in line:
            raise ValidationError(f"{path.name}: bad frontmatter line: {line!r}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value in (">", ">-", "|", "|-"):
            value = ""
        data[key] = value
    return data


def validate(root: pathlib.Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    def err(message: str) -> None:
        errors.append(message)

    version_file = root / "VERSION"
    version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else ""
    if not VERSION_RE.match(version):
        err(f"VERSION is missing or not semver: {version!r}")

    try:
        manifest = load_json(root / "skills-manifest.json")
    except ValidationError as exc:
        return {"ok": False, "errors": errors + [str(exc)], "warnings": warnings, "skills": []}

    if manifest.get("schema") != 1:
        err("skills-manifest.json: schema must be 1")
    if str(manifest.get("version") or "") != version:
        err(f"skills-manifest.json version {manifest.get('version')!r} != VERSION {version!r}")
    if not NAME_RE.match(str(manifest.get("name") or "")):
        err("skills-manifest.json: invalid name")

    packs_rel = str(manifest.get("packsFile") or "packs/skill-packs.json")
    try:
        packs_data = load_json(root / packs_rel)
    except ValidationError as exc:
        return {"ok": False, "errors": errors + [str(exc)], "warnings": warnings, "skills": []}
    if packs_data.get("schema") != 1:
        err(f"{packs_rel}: schema must be 1")
    packs = packs_data.get("packs")
    if not isinstance(packs, dict) or not packs:
        err(f"{packs_rel}: packs must be a non-empty object")
        packs = {}

    entries = manifest.get("skills")
    if not isinstance(entries, list) or not entries:
        err("skills-manifest.json: skills must be a non-empty list")
        entries = []

    skills_root = root / "skills"
    seen: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            err("skills-manifest.json: each skill entry must be an object")
            continue
        name = str(entry.get("name") or "")
        if not NAME_RE.match(name):
            err(f"invalid skill name: {name!r}")
            continue
        if name in seen:
            err(f"duplicate skill in manifest: {name}")
            continue
        seen[name] = entry
        rel = str(entry.get("path") or "")
        expected_rel = f"skills/{name}"
        if rel != expected_rel:
            err(f"{name}: path must be {expected_rel!r}, got {rel!r}")
        skill_dir = root / rel
        skill_md = skill_dir / SKILL_FILE
        if not skill_dir.is_dir():
            err(f"{name}: folder {rel} is missing")
            continue
        if not skill_md.is_file():
            err(f"{name}: {rel}/{SKILL_FILE} is missing")
            continue
        try:
            fm = read_frontmatter(skill_md)
        except ValidationError as exc:
            err(f"{name}: {exc}")
            continue
        if fm.get("name") != name:
            err(f"{name}: frontmatter name is {fm.get('name')!r}")
        if not fm.get("description"):
            err(f"{name}: frontmatter description is empty")
        skill_version = str(entry.get("version") or "")
        if not VERSION_RE.match(skill_version):
            err(f"{name}: manifest version is not semver: {skill_version!r}")
        fm_version = fm.get("version")
        if fm_version and fm_version != skill_version:
            err(f"{name}: SKILL.md version {fm_version!r} != manifest version {skill_version!r}")
        if not fm_version:
            warnings.append(f"{name}: SKILL.md has no version field (manifest says {skill_version})")
        pack = str(entry.get("pack") or "")
        if pack not in packs:
            err(f"{name}: pack {pack!r} is not defined in {packs_rel}")
        results.append(
            {
                "name": name,
                "path": rel,
                "version": skill_version,
                "pack": pack,
                "files": sorted(str(p.relative_to(skill_dir)).replace("\\", "/") for p in skill_dir.rglob("*") if p.is_file()),
            }
        )

    on_disk = sorted(p.name for p in skills_root.iterdir() if p.is_dir()) if skills_root.is_dir() else []
    for extra in on_disk:
        if extra not in seen:
            err(f"skills/{extra} exists but is not listed in skills-manifest.json")

    packed: dict[str, list[str]] = {}
    for pack_name, pack in packs.items():
        if not isinstance(pack, dict):
            err(f"pack {pack_name}: must be an object")
            continue
        if not NAME_RE.match(str(pack_name)):
            err(f"invalid pack name: {pack_name!r}")
        if not str(pack.get("description") or "").strip():
            err(f"pack {pack_name}: description is empty")
        members = pack.get("skills")
        if not isinstance(members, list) or not members:
            err(f"pack {pack_name}: skills must be a non-empty list")
            continue
        packed[pack_name] = [str(m) for m in members]
        for member in members:
            if member not in seen:
                err(f"pack {pack_name}: unknown skill {member!r}")
            elif str(seen[member].get("pack") or "") != pack_name:
                err(f"pack {pack_name}: skill {member!r} belongs to pack {seen[member].get('pack')!r}")
    for name, entry in seen.items():
        if str(entry.get("pack") or "") in packs and name not in packed.get(str(entry.get("pack")), []):
            err(f"pack {entry.get('pack')}: does not list skill {name!r}")

    return {
        "ok": not errors,
        "version": version,
        "skills": results,
        "packs": {name: {"title": str(p.get("title") or name), "skills": packed.get(name, [])} for name, p in packs.items() if isinstance(p, dict)},
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Yap skills, packs, and manifest.")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Repository root (default: Yap repo).")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--list", action="store_true", help="List skills and packs.")
    parser.add_argument("--quiet", action="store_true", help="Print only errors.")
    args = parser.parse_args(argv)

    report = validate(pathlib.Path(args.root))
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.list:
        for skill in report.get("skills", []):
            print(f"{skill['name']:<22} {skill['version']:<8} {skill['pack']:<14} {len(skill['files'])} file(s)")
        print("")
        for name, pack in report.get("packs", {}).items():
            print(f"pack {name}: {', '.join(pack['skills'])}")
    elif not args.quiet:
        for warning in report.get("warnings", []):
            print(f"WARN  {warning}")
        for error in report.get("errors", []):
            print(f"FAIL  {error}")
        if report["ok"]:
            count = len(report.get("skills", []))
            packs = len(report.get("packs", {}))
            print(f"validate_skills: PASS ({count} skills in {packs} packs, version {report.get('version', '?')})")
    else:
        for error in report.get("errors", []):
            print(f"FAIL  {error}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
