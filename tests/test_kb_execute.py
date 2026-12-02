from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "skill" / "scripts" / "kb_execute.py"
SPEC = importlib.util.spec_from_file_location("kb_execute", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
kb_execute = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kb_execute)


class _FakeResponse:
    def __init__(self, body: bytes, headers: dict[str, str] | None = None) -> None:
        self._body = body
        self.headers = headers or {}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def _header_lookup(request, name: str) -> str | None:
    target = name.lower()
    for key, value in request.header_items():
        if key.lower() == target:
            return value
    return None


class ApplyAtomixScopeHeaderTest(unittest.TestCase):
    def test_no_env_does_not_add_header(self) -> None:
        result = kb_execute.apply_atomix_scope_header({"X-Trace": "1"}, environ={})
        self.assertEqual(result, {"X-Trace": "1"})

    def test_blank_env_does_not_add_header(self) -> None:
        result = kb_execute.apply_atomix_scope_header({}, environ={"KB_ATOMIX_SCOPE_ID": "   \t\n "})
        self.assertEqual(result, {})

    def test_env_adds_trimmed_scope_header(self) -> None:
        result = kb_execute.apply_atomix_scope_header(
            {"X-Custom": "v"},
            environ={"KB_ATOMIX_SCOPE_ID": "  scope_exp-01  "},
        )
        self.assertEqual(result, {"X-Custom": "v", "X-Atomix-Scope-Id": "scope_exp-01"})

    def test_explicit_header_takes_precedence_case_insensitively(self) -> None:
        result = kb_execute.apply_atomix_scope_header(
            {"x-atomix-scope-id": "explicit-scope"},
            environ={"KB_ATOMIX_SCOPE_ID": "env-scope"},
        )
        self.assertEqual(result, {"x-atomix-scope-id": "explicit-scope"})


class MainHeaderPropagationTest(unittest.TestCase):
    def _run_main(self, argv: list[str], env: dict[str, str], response: _FakeResponse):
        captured: list = []

        def fake_urlopen(request, timeout=30.0):
            captured.append(request)
            return response

        base_env = {
            "KB_EXECUTE_URL": "https://ais.example.com",
            "KB_TOKEN": "tk_test_token",
            **env,
        }
        with (
            mock.patch.dict(os.environ, base_env, clear=True),
            mock.patch.object(sys, "argv", ["kb_execute.py", *argv]),
            mock.patch.object(kb_execute.urllib.request, "urlopen", side_effect=fake_urlopen),
            mock.patch("sys.stdout", new_callable=io.StringIO),
        ):
            rc = kb_execute.main()
        self.assertEqual(len(captured), 1)
        return rc, captured[0]

    def test_execute_without_scope_env_has_no_scope_header(self) -> None:
        resp = _FakeResponse(json.dumps({"data": {"success": True}}).encode("utf-8"))
        rc, req = self._run_main(["kb ls"], env={}, response=resp)
        self.assertEqual(rc, 0)
        self.assertEqual(req.full_url, "https://ais.example.com/kb/atomix/execute")
        self.assertIsNone(_header_lookup(req, "X-Atomix-Scope-Id"))

    def test_execute_with_scope_env_sets_scope_header(self) -> None:
        resp = _FakeResponse(json.dumps({"data": {"success": True}}).encode("utf-8"))
        rc, req = self._run_main(["kb ls"], env={"KB_ATOMIX_SCOPE_ID": "vse_scope_42"}, response=resp)
        self.assertEqual(rc, 0)
        self.assertEqual(_header_lookup(req, "X-Atomix-Scope-Id"), "vse_scope_42")

    def test_execute_explicit_header_overrides_env(self) -> None:
        resp = _FakeResponse(json.dumps({"data": {"success": True}}).encode("utf-8"))
        rc, req = self._run_main(
            ["--header", "x-atomix-scope-id=manual_scope", "kb ls"],
            env={"KB_ATOMIX_SCOPE_ID": "env_scope"},
            response=resp,
        )
        self.assertEqual(rc, 0)
        self.assertEqual(_header_lookup(req, "X-Atomix-Scope-Id"), "manual_scope")

    def test_download_file_receives_scope_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = os.path.join(tmpdir, "out.bin")
            resp = _FakeResponse(b"binary-content", headers={"Content-Type": "application/octet-stream"})
            rc, req = self._run_main(
                ["--download-code", "FILE123", "--save-to", target],
                env={"KB_ATOMIX_SCOPE_ID": "scope_dl_1"},
                response=resp,
            )
            self.assertEqual(rc, 0)
            self.assertIn("/openapi/partner/sage/file/download", req.full_url)
            self.assertEqual(_header_lookup(req, "X-Atomix-Scope-Id"), "scope_dl_1")
            self.assertEqual(Path(target).read_bytes(), b"binary-content")

    def test_get_download_link_receives_scope_header(self) -> None:
        resp = _FakeResponse(json.dumps({"data": {"url": "https://cdn.example.com/f"}}).encode("utf-8"))
        rc, req = self._run_main(
            ["--download-link-code", "FILE123"],
            env={"KB_ATOMIX_SCOPE_ID": "scope_link_1"},
            response=resp,
        )
        self.assertEqual(rc, 0)
        self.assertIn("/openapi/partner/sage/file/downloadLink", req.full_url)
        self.assertEqual(_header_lookup(req, "X-Atomix-Scope-Id"), "scope_link_1")

    def test_command_file_preserves_crlf_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cmd_file = Path(tmpdir) / "edit.txt"
            raw_cmd = 'kb edit --code DOC1 --old-string "<p>ONE</p>\r\n<p>TWO</p>" --new-string "<p>OK</p>"'
            cmd_file.write_bytes(raw_cmd.encode("utf-8"))
            resp = _FakeResponse(json.dumps({"data": {"success": True}}).encode("utf-8"))
            rc, req = self._run_main(["--command-file", str(cmd_file)], env={}, response=resp)
            self.assertEqual(rc, 0)
            payload = json.loads((req.data or b"{}").decode("utf-8"))
            self.assertEqual(payload.get("command"), raw_cmd)


if __name__ == "__main__":
    unittest.main()
