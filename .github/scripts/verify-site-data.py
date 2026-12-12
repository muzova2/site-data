#!/usr/bin/env python3
"""Verify the public GitHub Pages files against the hashes staged by this job."""
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

PUBLIC = 'https://muzova2.github.io/site-data/'


def matches(path, expected, attempt):
    url = f'{PUBLIC}{quote(path)}?verify={os.environ.get("GITHUB_RUN_ID", "local")}-{attempt}'
    try:
        with urlopen(url, timeout=10) as response:
            return hashlib.sha256(response.read()).hexdigest() == expected
    except (OSError, URLError):
        return False


def main():
    manifest = Path(os.environ['RUNNER_TEMP']) / 'bulka-published.tsv'
    if not manifest.exists():
        print('Нет файлов, успешно подготовленных к проверке публикации.')
        return 1
    expected = dict(line.split('\t', 1) for line in manifest.read_text().splitlines() if line)
    if not expected:
        return 1
    total = len(expected)
    deadline = time.monotonic() + 240
    attempt = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        while expected and time.monotonic() < deadline:
            attempt += 1
            targets = list(expected.items())
            results = pool.map(lambda item: matches(*item, attempt), targets)
            for (path, _), ok in zip(targets, results):
                if ok:
                    del expected[path]
            if expected and time.monotonic() < deadline:
                time.sleep(10)
    if expected:
        print('::error::GitHub Pages не подтвердил файлы: ' + ', '.join(expected))
        return 1
    print(f'GitHub Pages отдаёт ожидаемую версию всех {total} файлов.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
