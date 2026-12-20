"""Exercise the generated V4.1 plists with the reference action interpreter."""

import unittest
from compiler.validate import run


class SessionTests(unittest.TestCase):
    def test_session(self):
        for name in ("NanoV4", "MicroV4", "ExperimentalV4"):
            with self.subTest(name=name):

                def session(*choices):
                    return run(name, list(choices))[0]

                self.assertEqual(session("Done"), [])
                check, about = session("Diagnostics", "About this model", "Done")
                self.assertIn("passed • -62", check)
                self.assertIn(name, about)
                short, normal = session(
                    "Settings",
                    "Reply length",
                    "1 word",
                    "Settings",
                    "Reply details",
                    "Show counts",
                    "Example prompts",
                    "Hello",
                    "Main menu",
                    "Settings",
                    "Restore defaults",
                    "Chat with AI",
                    "hello",
                    "Done",
                )
                self.assertEqual(
                    short, "AI • hello\n\nInput words • 1\nReply words • 1.0"
                )
                self.assertEqual(normal, "AI • hello there")
                warning, first, second, history, cleared, empty = session(
                    "Settings",
                    "Back",
                    "Example prompts",
                    "Back",
                    "Chat history",
                    "Back",
                    "Chat with AI",
                    "word " * 25,
                    "Chat with AI",
                    "hello",
                    "Ask again",
                    "how are you",
                    "Main menu",
                    "Chat history",
                    "View history",
                    "Chat history",
                    "Clear history",
                    "Chat history",
                    "View history",
                    "Done",
                )
                self.assertIn("24 words", warning)
                self.assertEqual(first, normal)
                self.assertIn("You • hello\n" + first, history)
                self.assertIn("You • how are you\n" + second, history)
                self.assertIn("cleared", cleared)
                self.assertIn("No replies yet", empty)


if __name__ == "__main__":
    unittest.main()
