#!/usr/bin/env python
from __future__ import print_function

import json
import os
import sqlite3
import sys


def connect(path):
    directory = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(directory):
        os.makedirs(directory)
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS translations ("
        "query TEXT PRIMARY KEY COLLATE NOCASE, "
        "translation TEXT NOT NULL, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
    )
    return connection


def save_translation(connection, translations):
    query = translations.get("text", "").strip()
    for result in translations.get("results", []):
        paraphrase = result.get("paraphrase", "")
        explains = result.get("explains", [])
        if explains:
            value = explains[0]
            break
        if paraphrase and query.lower() != paraphrase.lower():
            value = paraphrase
            break
    else:
        return

    if query and value:
        connection.execute(
            "INSERT OR IGNORE INTO translations (query, translation) VALUES (?, ?)",
            (query, value),
        )


def main():
    operation, database = sys.argv[1:3]
    payload = json.loads(sys.stdin.read() or "{}")
    connection = connect(database)
    try:
        if operation == "save":
            save_translation(connection, payload.get("translations", {}))
            connection.commit()
            result = True
        elif operation == "export":
            rows = connection.execute(
                "SELECT query, translation FROM translations ORDER BY created_at, rowid"
            ).fetchall()
            connection.commit()
            result = rows
        else:
            raise ValueError("Unknown history operation: " + operation)
        output = json.dumps(result, ensure_ascii=False)
        if sys.version_info[0] < 3:
            output = output.encode("utf-8")
        sys.stdout.write(output)
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.stderr.write("History database error: %s\n" % error)
        sys.exit(1)
