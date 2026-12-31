"""Offline regression tests for the v2 marketplace contract."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from check import check, check_entry, check_files, load


def sample(slug: str = "demo", version: str = "1.2.3") -> dict:
    id_ = "com.example." + slug
    repo = "https://github.com/example/" + slug
    return {
        "id": id_,
        "name": {"en": "Demo", "zh": "Demo"},
        "author": "example",
        "description": {"en": "Demo extension", "zh": "Demo extension"},
        "homepage": repo,
        "packageUrl": f"{repo}/releases/download/v{version}/{id_}-{version}.zip",
        "latestVersion": version,
        "minHostVersion": "0.5.0",
        "updateFeedUrl": f"{repo}/releases/latest/download/latest.json",
    }


def doc(*entries: dict) -> dict:
    return {"schema": 2, "extensions": list(entries)}


class RegistryTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(check(doc(sample("a"), sample("b"))), [])

    def test_bad_v1_alias(self):
        entry = sample()
        entry["update_url"] = entry["updateFeedUrl"]
        self.assertIn("unknown field `update_url`", check_entry(entry))
        # In v0.5.0 update_url aliases packageUrl in Serde; including both can skip an entry.

    def test_requires_description_languages(self):
        for value in ("demo", {"en": "Demo"}, {"en": " ", "zh": "Demo"}):
            with self.subTest(value=value):
                entry = sample()
                entry["description"] = value
                self.assertTrue(check_entry(entry))

    def test_legacy_description(self):
        entry = sample()
        entry["description"]["en"] += " Requires 0.4.80"
        self.assertTrue(check_entry(entry))

    def test_wrong_package_urls(self):
        entry = sample()
        url = entry["packageUrl"]
        for replacement in (
            url.replace(".zip", ".tar.gz"),
            url.replace(".zip", ".json"),
            url.replace("v1.2.3", "v1.2.4"),
            url.replace("com.example.demo-1.2.3", "com.example.other-1.2.3"),
            entry["updateFeedUrl"],
            url.replace("https://", "http://"),
            url.replace("/example/demo/", "/example/other/"),
            url + "?foo=bar",
            url + "/",
        ):
            with self.subTest(url=replacement):
                candidate = {**entry, "packageUrl": replacement}
                self.assertTrue(check_entry(candidate))

    def test_homepage_and_feed(self):
        for homepage in ("https://github.com@example.org/a/b", "https://github.com/a/b#release", "https://github.com/a/..", "http://github.com/a/b"):
            with self.subTest(homepage=homepage):
                self.assertTrue(check_entry({**sample(), "homepage": homepage}))
        self.assertTrue(check_entry({**sample(), "updateFeedUrl": "https://github.com/example/demo/releases/latest/download/file.json"}))

    def test_versions(self):
        for version in ("01.2.3", "1.2", "1.2.3-alpha.1", "v1.2.3"):
            with self.subTest(version=version):
                self.assertTrue(check_entry(sample(version=version)))
        self.assertTrue(check_entry({**sample(), "minHostVersion": "0.4.80"}))

    def test_duplicate_and_unsorted_ids(self):
        self.assertTrue(check(doc(sample(), sample())))
        self.assertTrue(check(doc(sample("z"), sample("a"))))

    def test_bad_document_and_ids(self):
        for bad in (None, [], {}, {"schema": 1, "extensions": [sample()]}, {"schema": 2, "extensions": []}, doc(None)):
            with self.subTest(bad=bad):
                self.assertTrue(check(bad))
        for bad in ("Example.Demo", "example", "example./demo", "a." + "z" * 128):
            self.assertTrue(check_entry({**sample(), "id": bad}))

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load(b'{"schema":2,"schema":1,"extensions":[]}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load(b'{"extensions":[{"id":"a.b","id":"c.d"}],"schema":2}')

    def test_files_alias_sync_and_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "extensions.json"
            alias = Path(directory) / "registry.json"
            content = (json.dumps(doc(sample()), indent=2) + "\n").encode()
            registry.write_bytes(content)
            self.assertTrue(check_files(registry, alias))
            self.assertEqual(check_files(registry, alias, sync=True), [])
            self.assertEqual(alias.read_bytes(), content)
            self.assertEqual(check_files(registry, alias), [])
            alias.write_bytes(content + b"\n")
            self.assertTrue(check_files(registry, alias))
            self.assertEqual(check_files(registry, alias, sync=True), [])
            bad = copy.deepcopy(doc(sample()))
            bad["extensions"][0]["packageUrl"] = "https://evil.example/bad.zip"
            registry.write_bytes(json.dumps(bad).encode())
            self.assertTrue(check_files(registry, alias, sync=True))
            self.assertEqual(alias.read_bytes(), content, "invalid canonical file must not overwrite alias")


if __name__ == "__main__":
    unittest.main()
