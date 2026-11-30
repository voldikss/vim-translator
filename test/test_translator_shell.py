import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../script"))
import translator


class FakeProcess(object):
    def __init__(self, args, **kwargs):
        self.args = args

    def communicate(self):
        return "result\n", None


class TestShellEngineArguments(unittest.TestCase):
    def test_shell_metacharacters_remain_one_argument(self):
        text = "$(touch /tmp/vim-translator-test); 'quoted'"
        for engine, source, target in (
            (translator.TranslateShell(), "auto", "zh"),
            (translator.SdcvShell(), "en", "zh"),
        ):
            with patch("translator.subprocess.Popen", side_effect=FakeProcess) as popen:
                engine.translate(source, target, text)
            self.assertEqual(text, popen.call_args[0][0][-1])


if __name__ == "__main__":
    unittest.main()
