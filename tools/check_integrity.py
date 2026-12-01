"""Проверка целостности ключевых файлов проекта по эталонным SHA-256 хешам (ЛР 23)."""
import hashlib
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REFERENCE = {
    "src/backend/db.py": "792328255f3d48bb23bd6c6e72d4ec5c6f1c7b47e8f7ee2efe4662b8a9e7b6a8",
    "src/db/schema.sql": "a3948ba14c53edce2f529a9d2fddcb0315e55e867d89b5b7778dc0f27b6973f1",
    "README.md": "1a9827c611ed04498281a5f12fddc6c1e40a37f8f1ad223ae3c7cf5030986573",
}


def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        digest.update(file.read())
    return digest.hexdigest()


def main():
    all_ok = True
    for rel_path, expected in REFERENCE.items():
        actual = file_hash(os.path.join(ROOT, rel_path))
        status = "OK" if actual == expected else "ИЗМЕНЁН"
        all_ok = all_ok and actual == expected
        print(f"{status:8} {rel_path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
