import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.repo_analyzer import extract_reference_artifacts


class RepoAnalyzerTest(unittest.TestCase):
    def test_extract_reference_artifacts_returns_file_hits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file_path = root / "src" / "feature.ts"
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(
                "export function loadHolidayRule() {\n"
                "  return '/api/holiday/statutory';\n"
                "}\n",
                encoding="utf-8",
            )

            refs = extract_reference_artifacts(
                repo_name="patrol",
                root=root,
                keywords=["holiday", "statutory"],
                max_hits=5,
            )

            self.assertTrue(refs)
            self.assertEqual(refs[0].repo, "patrol")
            self.assertIn("feature.ts", refs[0].file)
            self.assertIn("statutory", refs[0].snippet)


if __name__ == "__main__":
    unittest.main()
