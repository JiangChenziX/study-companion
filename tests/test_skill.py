import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "study-companion" / "scripts"


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)

    def run_script(self, script, *args):
        env = dict(os.environ, STUDY_HOME=str(self.temp / "records"), PYTHONUTF8="1")
        return json.loads(subprocess.check_output(
            [sys.executable, str(SCRIPTS / script), *args], env=env, encoding="utf-8"
        ))

    def test_progress_by_course(self):
        self.run_script("study.py", "init")
        record = {"类型": "作答", "内容": "Example", "依据": "Synthetic test",
                  "知识点": "structure", "分项反馈": {"clarity": "Use a shorter example."}}
        path = self.temp / "input.json"
        path.write_text(json.dumps([{**record, "id": subject, "课程": subject}
                                    for subject in ("English", "Music")]), encoding="utf-8")
        self.run_script("study.py", "put", str(path))
        data = self.run_script("study.py", "stats", "--course", "Music")["structure"]
        self.assertEqual(data["总数"], 1)
        self.assertEqual(data["可判对错数"], 0)
        self.assertEqual(data["最近分项反馈"], record["分项反馈"])

    def test_example(self):
        files = self.run_script("publish.py", str(ROOT / "examples" / "algebra.json"), str(self.temp))
        paths = {Path(f).suffix: Path(f) for f in files}
        self.assertEqual(set(paths), {".docx", ".png", ".xmind"})
        with zipfile.ZipFile(paths[".docx"]) as doc:
            self.assertIn(b"<m:oMath>", doc.read("word/document.xml"))
            self.assertIn(b"Key idea", doc.read("word/document.xml"))
        with zipfile.ZipFile(paths[".xmind"]) as book:
            root = json.loads(book.read("content.json"))[0]["rootTopic"]
            self.assertEqual(len(root["children"]["attached"]), 3)
        self.assertTrue(paths[".png"].read_bytes().startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
