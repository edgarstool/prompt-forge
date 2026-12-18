import io
import unittest
from contextlib import redirect_stdout

from prompt_forge.cli import main
from prompt_forge.pipeline import run_pipeline


class MobileTests(unittest.TestCase):
    def test_cli_matches_artifact(self):
        goal = "改善 Hermes 登入速度"
        data = run_pipeline({"request": goal}).to_dict()
        mobile = data["composition"]["meta"]["one_paste"]
        self.assertIn("秒數", mobile)
        self.assertIn("逾時先查", mobile)
        self.assertIn("重跑跳過", mobile)
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["run", "--request", goal, "--one-paste"]), 0)
        self.assertEqual(out.getvalue(), mobile + "\n")

    def test_read_only(self):
        data = run_pipeline({"request": "檢查伺服器", "constraints": ["全程唯讀"],
                             "known_context": ["只看 Contabo"]})
        mobile = data.composition.meta["one_paste"]
        self.assertIn("只看 Contabo", mobile)
        self.assertIn("禁止寫入", mobile)
        self.assertNotIn("分批執行", mobile)

    def test_approval(self):
        mobile = run_pipeline({"request": "清理磁碟並刪除舊備份"}).composition.meta["one_paste"]
        self.assertIn("取得明確同意", mobile)
        self.assertIn("復原方式", mobile)
