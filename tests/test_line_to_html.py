"""Tests with made-up LINE chats. Run: python3 -m unittest discover -s tests -v"""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import line_to_html as line


class LineTests(unittest.TestCase):
    def fixture(self, name):
        return (ROOT / "tests" / "fixtures" / name).read_bytes()

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "line_to_html.py"), *map(str, args)],
                              capture_output=True)

    def test_japanese(self):
        m = line.parse(self.fixture("japanese.txt").decode("utf-8"))
        self.assertEqual(len(m), 8)
        self.assertTrue(m[0]["system"])
        self.assertEqual(m[0]["text"], "テスト花子が参加しました。")
        self.assertEqual((m[1]["sender"], m[1]["text"]), ("テスト太郎", "おはようございます。"))
        self.assertEqual(m[2]["text"], "[確認です]\n明日の予定は？\n\n駅で会いましょう。")
        self.assertEqual([(x["text"], x["omitted"]) for x in m[3:5]],
                         [("[スタンプ]", True), ("[写真]", True)])
        self.assertEqual(m[-1]["date"].isoformat(), "2024-01-06T14:05:00")

    def test_english(self):
        m = line.parse(self.fixture("english.txt").decode("utf-8"))
        self.assertEqual(len(m), 7)
        self.assertEqual([x["date"].strftime("%Y-%m-%d %H:%M") for x in m],
                         ["2024-01-05 00:00", "2024-01-05 09:15", "2024-01-05 12:00",
                          "2024-01-05 15:45", "2024-01-19 00:10", "2024-01-19 13:20",
                          "2024-01-19 13:21"])
        self.assertEqual(m[1]["text"], "First line\nSecond line")
        self.assertEqual([x["omitted"] for x in m[2:4]], [True, True])
        self.assertEqual(m[6]["text"], "Column A\tColumn B")

    def test_other_date_formats(self):
        for date in ["2024/01/19, Fri", "2024-01-19 Friday", "Fri, 19/01/2024",
                     "Friday, 01/19/2024", "2024.01.19 Friday", "2024/01/19(金)"]:
            with self.subTest(date=date):
                m = line.parse(date + "\n3:05 pm\tAlex\tHello\n")
                self.assertEqual(len(m), 1)
                self.assertEqual(m[0]["date"].isoformat(), "2024-01-19T15:05:00")

    def test_cli_encodings_hash_and_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fixture in ["japanese.txt", "english.txt"]:
                original = self.fixture(fixture)
                plain = self.run_cli(ROOT / "tests" / "fixtures" / fixture).stdout.decode("utf-8")
                for bom in [b"", b"\xef\xbb\xbf"]:
                    for crlf in [False, True]:
                        with self.subTest(fixture=fixture, bom=bool(bom), crlf=crlf):
                            data = bom + (original.replace(b"\n", b"\r\n") if crlf else original)
                            path = Path(tmp) / fixture
                            path.write_bytes(data)
                            result = self.run_cli(path)
                            self.assertEqual(result.returncode, 0, result.stderr)
                            out = result.stdout.decode("utf-8")
                            digest = hashlib.sha256(data).hexdigest()
                            self.assertIn(digest, out.split("</header>")[0])
                            expected = plain.replace(hashlib.sha256(original).hexdigest(), digest)
                            self.assertEqual(out, expected)
                            self.assertIn("https://martincrescenzo-dotcom.github.io/chatexhibit/line-chat-history-to-pdf/", out)
                            self.assertNotIn("<script", out)
                            self.assertNotIn("<link", out)
                            self.assertNotIn("\ufeff", out)
                            if fixture == "english.txt":
                                self.assertIn("&lt;script&gt;", out)
                                self.assertIn("<h2>2024-01-05 Friday</h2>", out)
                            else:
                                self.assertIn("&lt;b&gt;架空&lt;/b&gt; &amp;", out)

    def test_escape_all_user_fields(self):
        text = "[LINE] Chat history with <x>\nSaved on: <y>\n2024.01.05 Friday\n10:00\t& Alex\thi"
        out = "\n".join(line.render(line.parse(text), text, "<file>&'.txt", "0" * 64))
        for raw in ["<x>", "<y>", "<file>"]:
            self.assertNotIn(raw, out)
        self.assertIn("&lt;x&gt;", out)
        self.assertIn("&lt;y&gt;", out)
        self.assertIn("&lt;file&gt;&amp;&#x27;.txt", out)
        tagged = "2024.01.05 Friday\n10:00\t<sender>\thi"
        out = "\n".join(line.render(line.parse(tagged), tagged, "a.txt", "0" * 64))
        self.assertIn("&lt;sender&gt;", out)

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.txt"
            for data in [b"", b"not a chat", b"\xff\xfe\x00"]:
                path.write_bytes(data)
                result = self.run_cli(path)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)
            result = self.run_cli(Path(tmp) / "missing.txt")
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
