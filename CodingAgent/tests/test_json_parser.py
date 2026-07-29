import unittest
from Agents.CodingAgent.utils.json_parser import parse_json_from_llm


class TestJsonParser(unittest.TestCase):

    def test_raw_json(self):
        raw = '{"status": "PASS", "next_agent": "FINISH"}'
        parsed = parse_json_from_llm(raw)
        self.assertEqual(parsed["status"], "PASS")

    def test_markdown_code_block(self):
        raw = """```json
{
    "status": "FAIL",
    "next_agent": "Coder"
}
```"""
        parsed = parse_json_from_llm(raw)
        self.assertEqual(parsed["status"], "FAIL")

    def test_surrounding_text(self):
        raw = """Here is your review:
{
    "status": "PASS",
    "next_agent": "FINISH"
}
Hope this helps!"""
        parsed = parse_json_from_llm(raw)
        self.assertEqual(parsed["status"], "PASS")

    def test_invalid_json_raises(self):
        with self.assertRaises(ValueError):
            parse_json_from_llm("This is not JSON at all.")


if __name__ == "__main__":
    unittest.main()
