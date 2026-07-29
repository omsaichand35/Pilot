import unittest

from Agents.CodingAgent.utils.input_reader import read_user_query


class TestInputReader(unittest.TestCase):

    def test_single_line_input_is_returned_unchanged(self):
        prompts = []

        def fake_input(prompt=""):
            prompts.append(prompt)
            return "Build a calculator"

        self.assertEqual(read_user_query(input_func=fake_input), "Build a calculator")
        self.assertEqual(prompts, ["\nYou: "])

    def test_multiline_input_until_end_marker(self):
        values = iter([
            "/multi",
            "# Title",
            "",
            "Build the app.",
            "/end",
        ])
        messages = []

        result = read_user_query(
            input_func=lambda prompt="": next(values),
            print_func=messages.append,
        )

        self.assertEqual(result, "# Title\n\nBuild the app.")
        self.assertEqual(
            messages,
            ["Multiline mode. Paste your prompt below, then type /end on its own line."],
        )

    def test_multiline_commands_are_case_insensitive(self):
        values = iter([":MULTI", "first", "second", "/END"])

        result = read_user_query(
            input_func=lambda prompt="": next(values),
            print_func=lambda message: None,
        )

        self.assertEqual(result, "first\nsecond")


if __name__ == "__main__":
    unittest.main()
