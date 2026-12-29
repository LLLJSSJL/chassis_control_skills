import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "router/chassis-skills/scripts"))
from share_check import check_public_text


class TestShareCheck(unittest.TestCase):
    def test_private_values_are_never_echoed(self):
        for line in (
            "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
            'db_password = "invalid value"',
            '{"apiKey":"invalid-value"}',
            "export SERVICE_TOKEN=invalid123",
            "client_secret: 'invalid-value'",
            "密码：无效样例",
            'headers = {"Cookie": "id=invalid; foo=bar"}',
            "Set-Cookie: abc=invalid",
            "JSESSIONID=invalid;",
            "Authorization: Bearer " + "deadbeef" * 3,
            "ghp_" + "0" * 36,
            r"C:\Users\Example Person\Documents",
            r"D:\\Users\\示例\\project",
            "C:/Users/example/AppData",
            "/Users/example/project",
            "/home/example/.local",
        ):
            with self.subTest(line=line):
                with self.assertRaises(ValueError) as error:
                    check_public_text("private/scripts/example.md", "one\ntwo\n" + line)
                self.assertRegex(str(error.exception), r"^example\.md:3: (私钥|访问令牌|个人目录|明文凭据或 Cookie)$")

    def test_documentation_and_templates(self):
        for line in (
            "请勿上传任何密码、Cookie 和令牌。",
            "https://github.com/users/example/project",
            r"C:\Users\<username>\Documents",
            r"C:\Users\Public\Documents",
            "/home/${USER}/project",
            "api_key = os.environ['SERVICE_KEY']",
            "token = process.env.API_TOKEN",
            "password = getpass('Password')",
            "apiKey: $env:API_KEY",
            'token = "${TOKEN}"',
            "Authorization: Bearer <token>",
            "Authorization: Bearer YOUR_TOKEN_HERE",
            "Basic prerequisites for installing this skill",
            '{"password": "YOUR_PASSWORD", "token": null}',
            "if password == input_value:",
        ):
            with self.subTest(line=line):
                self.assertIsNone(check_public_text("sample.md", line))

    def test_existing_skills(self):
        for name in ("hfut-library", "blf-to-matlab-plot"):
            folder = ROOT / "skills" / name
            self.assertTrue((folder / "SKILL.md").is_file())
            for path in folder.rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts:
                    check_public_text(str(path.relative_to(folder)), path.read_text(encoding="utf-8"))
