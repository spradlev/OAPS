#!/usr/bin/env python3
"""Dependency-free checks for OAPS 1.1.0 manifest packages."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
ROLE_PATTERN = re.compile(r"^ROLE-[A-Za-z0-9-]+$")
ROOT_KEYS = {
    "manifest_version",
    "package_naming",
    "asset",
    "w3c_prov_mapping_hints",
    "rubric_checks",
}
ASSET_KEYS = {
    "filename",
    "media_type",
    "sha256",
    "duration_seconds",
    "dimensions_px",
    "technical_profile",
    "processing_steps",
    "c2pa",
    "sidecars",
}


class ManifestErrors:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def add(self, location: str, message: str) -> None:
        self.messages.append(f"{location}: {message}")


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and SHA256_PATTERN.fullmatch(value) is not None


def _check_manifest(path: Path, manifest: Any, no_disk: bool) -> list[str]:
    errors = ManifestErrors()
    if not isinstance(manifest, dict):
        return ["$: manifest must be a JSON object"]

    missing = ROOT_KEYS - manifest.keys()
    extra = manifest.keys() - ROOT_KEYS
    for key in sorted(missing):
        errors.add("$", f"missing required property '{key}'")
    for key in sorted(extra):
        errors.add("$", f"unevaluated property '{key}' is not allowed")

    if manifest.get("manifest_version") != "1.1.0":
        errors.add("$.manifest_version", "must be '1.1.0'")

    naming = manifest.get("package_naming")
    if isinstance(naming, dict):
        if set(naming) != {"separator", "filename_tokens"}:
            errors.add("$.package_naming", "must contain only separator and filename_tokens")
        separator = naming.get("separator")
        tokens = naming.get("filename_tokens")
        if separator != "_":
            errors.add("$.package_naming.separator", "must be '_'")
        if (
            not isinstance(tokens, list)
            or len(tokens) < 2
            or any(not isinstance(token, str) or not token for token in tokens)
        ):
            errors.add("$.package_naming.filename_tokens", "must be an array of at least two non-empty strings")
        else:
            expected = separator.join(tokens) + ".manifest.json"
            if path.name != expected:
                errors.add(
                    "$.package_naming.filename_tokens",
                    f"tokens name '{expected}', but manifest file is '{path.name}'",
                )
    elif "package_naming" in manifest:
        errors.add("$.package_naming", "must be an object")

    asset = manifest.get("asset")
    if isinstance(asset, dict):
        absent = {"filename", "media_type", "sha256", "processing_steps", "c2pa"} - asset.keys()
        unknown = asset.keys() - ASSET_KEYS
        for key in sorted(absent):
            errors.add("$.asset", f"missing required property '{key}'")
        for key in sorted(unknown):
            errors.add("$.asset", f"unevaluated property '{key}' is not allowed")

        filename = asset.get("filename")
        if not isinstance(filename, str) or not filename:
            errors.add("$.asset.filename", "must be a non-empty string")
        elif not no_disk and not (path.parent / filename).is_file():
            errors.add("$.asset.filename", f"referenced asset '{filename}' does not exist")

        media_type = asset.get("media_type")
        if media_type not in {"audio", "image", "video"}:
            errors.add("$.asset.media_type", "must be one of audio, image, or video")
        if not _is_sha256(asset.get("sha256")):
            errors.add("$.asset.sha256", "must be a lowercase 64-character SHA-256 digest")

        if media_type == "audio":
            _check_audio(asset, errors)
        elif media_type == "image":
            _check_image(asset, errors)
        elif media_type == "video":
            _check_video(asset, errors)

        _check_steps(asset.get("processing_steps"), asset.get("sha256"), errors)
        _check_c2pa(asset.get("c2pa"), errors)
        _check_sidecars(asset.get("sidecars", []), path, no_disk, errors)
    elif "asset" in manifest:
        errors.add("$.asset", "must be an object")

    hints = manifest.get("w3c_prov_mapping_hints")
    roles: set[str] = set()
    if isinstance(hints, dict):
        if set(hints) != {"agent_role_ids"}:
            errors.add("$.w3c_prov_mapping_hints", "must contain only agent_role_ids")
        role_ids = hints.get("agent_role_ids")
        if not isinstance(role_ids, list) or any(
            not isinstance(role_id, str) or ROLE_PATTERN.fullmatch(role_id) is None
            for role_id in role_ids
        ):
            errors.add("$.w3c_prov_mapping_hints.agent_role_ids", "must contain ROLE-* identifiers")
        else:
            if len(set(role_ids)) != len(role_ids):
                errors.add("$.w3c_prov_mapping_hints.agent_role_ids", "must not contain duplicates")
            roles.update(role_ids)
    elif "w3c_prov_mapping_hints" in manifest:
        errors.add("$.w3c_prov_mapping_hints", "must be an object")

    if isinstance(asset, dict):
        for role_id, location in _role_ids(asset, "$.asset"):
            if role_id not in roles:
                errors.add(location, f"role '{role_id}' is missing from w3c_prov_mapping_hints.agent_role_ids")

    _check_rubric(manifest.get("rubric_checks"), errors)
    return errors.messages


def _check_audio(asset: dict[str, Any], errors: ManifestErrors) -> None:
    if not isinstance(asset.get("duration_seconds"), (int, float)) or asset["duration_seconds"] <= 0:
        errors.add("$.asset.duration_seconds", "is required for audio and must be greater than zero")
    profile = asset.get("technical_profile")
    required = {"container", "audio_codec", "sample_rate_hz", "channels"}
    _check_profile(profile, required, errors)


def _check_image(asset: dict[str, Any], errors: ManifestErrors) -> None:
    _check_dimensions(asset.get("dimensions_px"), errors)
    _check_profile(asset.get("technical_profile"), {"container", "color_space"}, errors)


def _check_video(asset: dict[str, Any], errors: ManifestErrors) -> None:
    if not isinstance(asset.get("duration_seconds"), (int, float)) or asset["duration_seconds"] <= 0:
        errors.add("$.asset.duration_seconds", "is required for video and must be greater than zero")
    _check_dimensions(asset.get("dimensions_px"), errors)
    _check_profile(
        asset.get("technical_profile"),
        {"container", "video_codec", "frame_rate_fps", "audio_track"},
        errors,
    )


def _check_profile(profile: Any, required: set[str], errors: ManifestErrors) -> None:
    if not isinstance(profile, dict):
        errors.add("$.asset.technical_profile", "is required for this media type and must be an object")
        return
    missing = required - profile.keys()
    unknown = profile.keys() - {
        "container",
        "audio_codec",
        "video_codec",
        "sample_rate_hz",
        "channels",
        "frame_rate_fps",
        "audio_track",
        "color_space",
    }
    for key in sorted(missing):
        errors.add("$.asset.technical_profile", f"missing required property '{key}'")
    for key in sorted(unknown):
        errors.add("$.asset.technical_profile", f"unevaluated property '{key}' is not allowed")


def _check_dimensions(dimensions: Any, errors: ManifestErrors) -> None:
    if not isinstance(dimensions, dict):
        errors.add("$.asset.dimensions_px", "is required for this media type and must be an object")
        return
    if set(dimensions) != {"width", "height"}:
        errors.add("$.asset.dimensions_px", "must contain only width and height")
    for key in ("width", "height"):
        value = dimensions.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            errors.add(f"$.asset.dimensions_px.{key}", "must be a positive integer")


def _check_steps(steps: Any, final_sha: Any, errors: ManifestErrors) -> None:
    if not isinstance(steps, list) or not steps:
        errors.add("$.asset.processing_steps", "must contain at least one processing step")
        return
    previous_output: str | None = None
    for index, step in enumerate(steps):
        location = f"$.asset.processing_steps[{index}]"
        if not isinstance(step, dict):
            errors.add(location, "must be an object")
            continue
        expected_keys = {
            "step_id",
            "operation",
            "processing_type",
            "model_version",
            "input_sha256",
            "output_sha256",
            "operator_role_id",
        }
        for key in sorted({"step_id", "operation", "processing_type", "model_version", "input_sha256", "output_sha256"} - step.keys()):
            errors.add(location, f"missing required property '{key}'")
        for key in sorted(step.keys() - expected_keys):
            errors.add(location, f"unevaluated property '{key}' is not allowed")
        if step.get("processing_type") not in {"ML", "non-ML"}:
            errors.add(f"{location}.processing_type", "must be 'ML' or 'non-ML'")
        if step.get("processing_type") == "non-ML" and step.get("model_version") is not None:
            errors.add(f"{location}.model_version", "must be null for a non-ML processing step")
        for key in ("input_sha256", "output_sha256"):
            if not _is_sha256(step.get(key)):
                errors.add(f"{location}.{key}", "must be a lowercase 64-character SHA-256 digest")
        input_sha = step.get("input_sha256")
        if previous_output is not None and input_sha != previous_output:
            errors.add(
                f"{location}.input_sha256",
                "breaks SHA-256 chain continuity with the preceding step's output_sha256",
            )
        output_sha = step.get("output_sha256")
        previous_output = output_sha if _is_sha256(output_sha) else None
    if previous_output is not None and previous_output != final_sha:
        errors.add("$.asset.sha256", "does not match the final processing step output_sha256")


def _check_c2pa(c2pa: Any, errors: ManifestErrors) -> None:
    if not isinstance(c2pa, dict):
        errors.add("$.asset.c2pa", "is required and must be an object")
        return
    if set(c2pa) - {"post_edit_status", "note"}:
        errors.add("$.asset.c2pa", "contains an unevaluated property")
    if c2pa.get("post_edit_status") not in {"intact", "broken_by_edit", "not_present", "unknown"}:
        errors.add("$.asset.c2pa.post_edit_status", "must be a recognized post-edit status")


def _check_sidecars(sidecars: Any, path: Path, no_disk: bool, errors: ManifestErrors) -> None:
    if not isinstance(sidecars, list):
        errors.add("$.asset.sidecars", "must be an array")
        return
    for index, sidecar in enumerate(sidecars):
        location = f"$.asset.sidecars[{index}]"
        if not isinstance(sidecar, dict):
            errors.add(location, "must be an object")
            continue
        if set(sidecar) - {"path", "media_type", "sha256"}:
            errors.add(location, "contains an unevaluated property")
        sidecar_path = sidecar.get("path")
        if not isinstance(sidecar_path, str) or not sidecar_path:
            errors.add(f"{location}.path", "must be a non-empty string")
        elif not no_disk and not (path.parent / sidecar_path).is_file():
            errors.add(f"{location}.path", f"referenced sidecar '{sidecar_path}' does not exist")
        if "sha256" in sidecar and not _is_sha256(sidecar["sha256"]):
            errors.add(f"{location}.sha256", "must be a lowercase 64-character SHA-256 digest")


def _check_rubric(checks: Any, errors: ManifestErrors) -> None:
    if not isinstance(checks, list) or not checks:
        errors.add("$.rubric_checks", "must contain at least one rubric check")
        return
    for index, check in enumerate(checks):
        location = f"$.rubric_checks[{index}]"
        if not isinstance(check, dict):
            errors.add(location, "must be an object")
            continue
        allowed = {"check_id", "result", "failure_or_limitation_note"}
        if set(check) - allowed:
            errors.add(location, "contains an unevaluated property")
        if not isinstance(check.get("check_id"), str) or not re.fullmatch(r"OAPS-1\.[0-9]+", check["check_id"]):
            errors.add(f"{location}.check_id", "must use the OAPS-1.N format")
        result = check.get("result")
        if result not in {"pass", "fail", "indeterminate"}:
            errors.add(f"{location}.result", "must be pass, fail, or indeterminate")
        if result == "indeterminate" and not check.get("failure_or_limitation_note"):
            errors.add(
                f"{location}.failure_or_limitation_note",
                "is required and must be non-empty when result is indeterminate",
            )


def _role_ids(value: Any, location: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_location = f"{location}.{key}"
            if key.endswith("_role_id") and isinstance(child, str):
                found.append((child, child_location))
            found.extend(_role_ids(child, child_location))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_role_ids(child, f"{location}[{index}]"))
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--schema",
        type=Path,
        default=Path("schemas/oaps-manifest-1.1.0.schema.json"),
        help="Draft 2020-12 schema file (default: %(default)s)",
    )
    parser.add_argument(
        "--no-disk",
        action="store_true",
        help="do not require referenced media assets and sidecars to exist on disk",
    )
    parser.add_argument("manifests", nargs="+", type=Path, help="manifest JSON files to validate")
    args = parser.parse_args(argv)

    try:
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"schema error: {error}", file=sys.stderr)
        return 2
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        print("schema error: expected JSON Schema Draft 2020-12", file=sys.stderr)
        return 2
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as error:
        print(f"schema error: {error}", file=sys.stderr)
        return 2
    schema_validator = Draft202012Validator(schema)

    failed = False
    for path in args.manifests:
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"{path}: cannot read JSON manifest: {error}")
            failed = True
            continue
        issues = [
            f"schema [{'.'.join(str(part) for part in error.absolute_path) or '<root>'}]: {error.message}"
            for error in sorted(
                schema_validator.iter_errors(manifest),
                key=lambda error: tuple(str(part) for part in error.absolute_path),
            )
        ]
        issues.extend(_check_manifest(path, manifest, args.no_disk))
        if issues:
            failed = True
            for issue in issues:
                print(f"{path}: {issue}")
        else:
            print(f"{path}: valid")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
