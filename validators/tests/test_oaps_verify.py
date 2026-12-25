import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "validators" / "oaps_verify.py"
EXAMPLES = ROOT / "examples"
VIDEO_NAME = "20261224_SEC6-B01_SpeechVideo_v1.1.0_Enhanced.manifest.json"


class OapsVerifyTests(unittest.TestCase):
    def test_all_three_examples_pass_without_media_files(self):
        examples = sorted(EXAMPLES.glob("*.manifest.json"))
        self.assertEqual(len(examples), 3)
        result = subprocess.run(
            [
                sys.executable,
                str(VALIDATOR),
                "--schema",
                str(ROOT / "schemas" / "oaps-manifest-1.1.0.schema.json"),
                "--no-disk",
                *(str(example) for example in examples),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _assert_invalid(self, mutate, expected_message, filename=VIDEO_NAME):
        source = json.loads((EXAMPLES / VIDEO_NAME).read_text(encoding="utf-8"))
        fixture = copy.deepcopy(source)
        mutate(fixture)
        with tempfile.TemporaryDirectory() as directory:
            fixture_path = Path(directory) / filename
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR),
                    "--schema",
                    str(ROOT / "schemas" / "oaps-manifest-1.1.0.schema.json"),
                    "--no-disk",
                    str(fixture_path),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(expected_message, result.stdout)

    def test_rejects_broken_sha256_chain_continuity(self):
        self._assert_invalid(
            lambda value: value["asset"]["processing_steps"][1].update(
                input_sha256="eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
            ),
            "breaks SHA-256 chain continuity",
        )

    def test_rejects_filename_token_mismatch(self):
        self._assert_invalid(
            lambda value: value["package_naming"]["filename_tokens"].__setitem__(2, "WrongAsset"),
            "tokens name",
        )

    def test_rejects_unmapped_role_identifier(self):
        self._assert_invalid(
            lambda value: value["w3c_prov_mapping_hints"]["agent_role_ids"].clear(),
            "is missing from w3c_prov_mapping_hints.agent_role_ids",
        )

    def test_rejects_model_version_on_non_ml_step(self):
        self._assert_invalid(
            lambda value: value["asset"]["processing_steps"][0].update(model_version="ffmpeg-7"),
            "must be null for a non-ML processing step",
        )

    def test_rejects_indeterminate_rubric_without_limitation_note(self):
        def mutate(value):
            check = value["rubric_checks"][0]
            check["result"] = "indeterminate"
            check.pop("failure_or_limitation_note", None)

        self._assert_invalid(
            mutate,
            "is required and must be non-empty when result is indeterminate",
        )


if __name__ == "__main__":
    unittest.main()
