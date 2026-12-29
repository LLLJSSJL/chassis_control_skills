"""Offline routing checks against the published catalog and a new entry."""

import json
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
match_skills = runpy.run_path(str(ROOT / "router/chassis-skills/scripts/matching.py"))["match_skills"]
SKILLS = json.loads((ROOT / "skills-index.json").read_text(encoding="utf-8"))["skills"]
LIBRARY = "hfut-library"
PLOTTING = "blf-to-matlab-plot"


class MatchingTests(unittest.TestCase):
    def test_library(self):
        for query in (
            "用合工大查一下半轴扭矩观测的论文",
            "到知网找几篇最新的文章",
            "查找 10.1109/EXAMPLE.123456",
            "IEEE   Xplore",
            "查几篇 MATLAB 控制论文",
            "Find papers on Simulink",
        ):
            with self.subTest(query=query):
                self.assertEqual(match_skills(query, SKILLS)[0]["name"], LIBRARY)

    def test_plotting(self):
        for query in (
            "把这份ＢＬＦ里的电机转速画出来",
            "记录.blf", "run.DBC", "转速．ＣＳＶ", "model.slx",
            "提取CAN报文", "分析 CAN 总线", "Inspect can signals",
            "对这个模型做 Simulink 离线回放",
        ):
            with self.subTest(query=query):
                self.assertEqual(match_skills(query, SKILLS)[0]["name"], PLOTTING)

    def test_no_false_hits(self):
        for query in (
            "", "   ", "Can you help with family?", "I can help you.",
            "canary dbcache mycsvs doiunknown xmatlab simulinker",
            "帮我把这句话翻译成英文",
        ):
            with self.subTest(query=query):
                self.assertEqual(match_skills(query, SKILLS), [])

    def test_explicit_skill(self):
        for identifier in ("hfut-library", "$HFUT-library", "＄ＨＦＵＴ－ｌｉｂｒａｒｙ"):
            result = match_skills(f"使用{identifier}检索 BLF、MATLAB、DBC 与 CAN 报文", SKILLS)
            self.assertEqual(result[0]["name"], LIBRARY)
            self.assertEqual(result[0]["matched"], [LIBRARY])

    def test_multiple_tasks(self):
        query = "在学校图书馆查文献，再用 MATLAB 给测试.blf 画图"
        result = match_skills(query, SKILLS)
        self.assertEqual({item["name"] for item in result}, {LIBRARY, PLOTTING})
        for item in result:
            self.assertEqual(set(item), {"name", "score", "matched"})
            self.assertIsInstance(item["score"], int)
            self.assertGreater(item["score"], 0)
            self.assertTrue(item["matched"])
        self.assertEqual(result, match_skills(query, list(reversed(SKILLS))))

    def test_new_entries_and_repeated_keywords(self):
        skills = [
            {"name": name, "keywords": ["标定", "标定工具", "A+B", "a+b"]}
            for name in ("tool-b", "tool-a")
        ]
        result = match_skills("标定工具 A+B", skills)
        self.assertEqual([s["name"] for s in result], ["tool-a", "tool-b"])
        self.assertEqual(result[0]["matched"], ["标定工具", "A+B"])
        self.assertEqual(result, match_skills("标定工具 标定工具 a+b", skills))
        self.assertEqual(match_skills("AAAB", skills), [])


if __name__ == "__main__":
    unittest.main()
