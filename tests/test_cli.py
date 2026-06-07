from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        return


class CliTests(unittest.TestCase):
    def test_cli_fetches_from_local_http_server_and_writes_json(self):
        handler = partial(QuietHandler, directory=str(FIXTURES))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{server.server_port}"
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                config = {
                    "title": "Local Digest",
                    "include": ["python"],
                    "exclude": ["sponsored"],
                    "feeds": [
                        {"name": "Local RSS", "url": f"{base_url}/rss.xml"},
                        {"name": "Local Atom", "url": f"{base_url}/atom.xml"},
                    ],
                }
                config_path = tmp_path / "feeds.json"
                output_path = tmp_path / "digest.json"
                cache_path = tmp_path / "cache.json"
                config_path.write_text(json.dumps(config), encoding="utf-8")

                env = os.environ.copy()
                env["PYTHONPATH"] = str(ROOT / "src")
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "rss_digest_builder",
                        "--config",
                        str(config_path),
                        "--format",
                        "json",
                        "--cache-file",
                        str(cache_path),
                        "--output",
                        str(output_path),
                        "--fail-on-feed-error",
                    ],
                    cwd=str(ROOT),
                    env=env,
                    text=True,
                    capture_output=True,
                    timeout=15,
                    check=False,
                )

                self.assertEqual(completed.returncode, 0, completed.stderr)
                payload = json.loads(output_path.read_text(encoding="utf-8"))
                self.assertEqual(payload["title"], "Local Digest")
                self.assertEqual(payload["count"], 1)
                self.assertEqual(payload["items"][0]["title"], "Python security digest")
                self.assertTrue(cache_path.exists())
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
