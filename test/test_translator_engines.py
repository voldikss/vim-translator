import json
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../script"))
import translator


class TestMyMemoryTranslator(unittest.TestCase):
    def test_translation_and_chinese_language_alias(self):
        engine = translator.MyMemoryTranslator()
        payload = json.dumps(
            {"responseStatus": 200, "responseData": {"translatedText": "你好"}}
        )
        with patch.object(engine, "http_get", return_value=payload) as request:
            result = engine.translate("auto", "zh", "hello")

        self.assertEqual("你好", result["paraphrase"])
        self.assertEqual(
            (engine.url, {"q": "hello", "langpair": "autodetect|zh-CN"}),
            request.call_args[0],
        )

    def test_api_error_is_failure(self):
        engine = translator.MyMemoryTranslator()
        payload = json.dumps({"responseStatus": 429, "responseDetails": "quota"})
        with patch.object(engine, "http_get", return_value=payload):
            self.assertIsNone(engine.translate("en", "zh", "hello"))


class TestDeepLTranslator(unittest.TestCase):
    def test_translation_uses_auth_and_omits_auto_source(self):
        payload = json.dumps({"translations": [{"text": "你好"}]})
        with patch.dict(os.environ, {"DEEPL_AUTH_KEY": "test-key"}, clear=False):
            engine = translator.DeepLTranslator()
            with patch.object(engine, "http_post_json", return_value=payload) as request:
                result = engine.translate("auto", "zh", "hello")

        self.assertEqual("你好", result["paraphrase"])
        self.assertEqual("https://api-free.deepl.com/v2/translate", request.call_args[0][0])
        self.assertEqual({"text": ["hello"], "target_lang": "ZH"}, request.call_args[0][1])
        self.assertEqual(
            {"Authorization": "DeepL-Auth-Key test-key"}, request.call_args[0][2]
        )

    def test_explicit_source_language_is_normalized(self):
        payload = json.dumps({"translations": [{"text": "hello"}]})
        with patch.dict(os.environ, {"DEEPL_AUTH_KEY": "test-key"}, clear=False):
            engine = translator.DeepLTranslator()
            with patch.object(engine, "http_post_json", return_value=payload) as request:
                engine.translate("zh-CN", "en", "你好")

        self.assertEqual("ZH", request.call_args[0][1]["source_lang"])

    def test_missing_key_is_failure(self):
        with patch.dict(os.environ, {}, clear=True):
            engine = translator.DeepLTranslator()
            self.assertIsNone(engine.translate("en", "zh", "hello"))


if __name__ == "__main__":
    unittest.main()
