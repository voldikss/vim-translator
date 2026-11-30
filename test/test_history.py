import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../script"))
import history


class TestHistoryDatabase(unittest.TestCase):
    def setUp(self):
        handle, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(handle)

    def tearDown(self):
        os.unlink(self.path)

    def test_save_deduplicates_query_case_insensitively(self):
        connection = history.connect(self.path)
        try:
            translations = {
                "text": "Hello",
                "results": [{"paraphrase": "你好", "explains": []}],
            }
            history.save_translation(connection, translations)
            translations["text"] = "hello"
            translations["results"][0]["paraphrase"] = "您好"
            history.save_translation(connection, translations)
            connection.commit()
            rows = connection.execute(
                "SELECT query, translation FROM translations"
            ).fetchall()
        finally:
            connection.close()

        self.assertEqual([("Hello", "你好")], rows)

if __name__ == "__main__":
    unittest.main()
