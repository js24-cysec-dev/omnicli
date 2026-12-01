#!/usr/bin/env python3
"""Unit tests for omnicli. Run with: python3 -m unittest discover -s tests -v"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import omnicli  # noqa: E402


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_data = os.environ.get("OMNICLI_DATA")
        os.environ["OMNICLI_DATA"] = str(ROOT)
        cls.catalog = omnicli.load_catalog()

    @classmethod
    def tearDownClass(cls):
        if cls.old_data is None:
            os.environ.pop("OMNICLI_DATA", None)
        else:
            os.environ["OMNICLI_DATA"] = cls.old_data

    def test_catalog_size_and_unique_ids(self):
        self.assertGreaterEqual(len(self.catalog.tools), 400)
        ids = [tool.id for tool in self.catalog.tools]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("nmap", self.catalog.by_id)
        self.assertIn("recon", self.catalog.bundles)

    def test_every_bundle_reference_exists(self):
        for name, bundle in self.catalog.bundles.items():
            self.assertTrue(bundle.tools, name)
            for tool_id in bundle.tools:
                self.assertIn(tool_id, self.catalog.by_id, f"{name}: {tool_id}")

    def test_parse_source_variants(self):
        self.assertEqual(omnicli.parse_source("apt:nmap"), omnicli.Source("apt", "nmap"))
        self.assertEqual(
            omnicli.parse_source("snap:code:classic"),
            omnicli.Source("snap", "code", "classic"),
        )
        self.assertEqual(
            omnicli.parse_source("manual:https://example.org/tool"),
            omnicli.Source("manual", "https://example.org/tool"),
        )
        self.assertEqual(
            omnicli.parse_source("go:github.com/ffuf/ffuf/v2@latest"),
            omnicli.Source("go", "github.com/ffuf/ffuf/v2@latest"),
        )
        with self.assertRaises(ValueError):
            omnicli.parse_source("manual:not-a-url")
        with self.assertRaises(ValueError):
            omnicli.parse_source("bogus:thing")

    def test_source_selection_prefers_available_manager(self):
        tool = self.catalog.by_id["nmap"]
        with patch("omnicli.manager_available", side_effect=lambda kind: kind == "choco"):
            selection = omnicli.select_source(tool, "windows")
        self.assertEqual(selection.source.kind, "choco")
        self.assertTrue(selection.available)

    def test_source_selection_falls_back_to_manual(self):
        tool = self.catalog.by_id["metasploit"]
        with patch("omnicli.manager_available", return_value=False):
            selection = omnicli.select_source(tool, "ubuntu")
        self.assertTrue(selection.manual)
        self.assertEqual(selection.source.kind, "manual")

    def test_source_selection_reports_missing_platform(self):
        tool = self.catalog.by_id["kali-linux-everything"]
        selection = omnicli.select_source(tool, "ubuntu")
        self.assertIn("not available", selection.issue)

    def test_install_step_commands(self):
        selections = [
            omnicli.Selection(self.catalog.by_id["nmap"], omnicli.Source("apt", "nmap"), True, False),
            omnicli.Selection(self.catalog.by_id["vscode"], omnicli.Source("snap", "code", "classic"), True, False),
            omnicli.Selection(
                self.catalog.by_id["nuclei"],
                omnicli.Source("go", "github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"),
                True,
                False,
            ),
            omnicli.Selection(self.catalog.by_id["nmap"], omnicli.Source("winget", "Insecure.Nmap"), True, False),
        ]
        steps = omnicli.build_install_steps(selections)
        commands = [step.cmd for step in steps]
        self.assertIn(["apt-get", "install", "-y", "nmap"], commands)
        self.assertIn(["snap", "install", "code", "--classic"], commands)
        self.assertIn(
            ["go", "install", "github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"],
            commands,
        )
        self.assertTrue(any(cmd and cmd[:2] == ["winget", "install"] for cmd in commands))

    def test_tool_dict_shape(self):
        data = omnicli.tool_dict(self.catalog.by_id["nmap"])
        self.assertEqual(data["id"], "nmap")
        self.assertIn("ubuntu", data["sources"])
        self.assertEqual(data["sources"]["ubuntu"][0]["kind"], "apt")

    def test_verify_catalog_clean(self):
        errors, warnings = omnicli.verify_catalog(self.catalog)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_verify_with_generated_apt_fixture(self):
        index = {"ubuntu": {}, "kali": {}}
        for tool in self.catalog.tools:
            for platform in ("ubuntu", "kali"):
                for source in tool.sources.get(platform, ()):
                    if source.kind == "apt":
                        index[platform][source.value] = {"section": "test"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.json"
            path.write_text(json.dumps(index), encoding="utf-8")
            errors, _ = omnicli.verify_catalog(self.catalog, str(path))
        self.assertEqual(errors, [])

    def test_verify_with_missing_apt_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.json"
            path.write_text(json.dumps({"ubuntu": {}, "kali": {}}), encoding="utf-8")
            errors, _ = omnicli.verify_catalog(self.catalog, str(path))
        self.assertTrue(any("apt package" in error for error in errors))


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_data = os.environ.get("OMNICLI_DATA")
        os.environ["OMNICLI_DATA"] = str(ROOT)

    @classmethod
    def tearDownClass(cls):
        if cls.old_data is None:
            os.environ.pop("OMNICLI_DATA", None)
        else:
            os.environ["OMNICLI_DATA"] = cls.old_data

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = omnicli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_list_ids(self):
        code, out, _ = self.run_cli("list", "--ids")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), len(omnicli.load_catalog().tools))

    def test_search_json(self):
        code, out, _ = self.run_cli("search", "subdomain", "--platform", "kali", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertTrue(data)
        self.assertTrue(all("id" in item for item in data))

    def test_info_json(self):
        code, out, _ = self.run_cli("info", "nuclei", "--platform", "ubuntu", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["id"], "nuclei")
        self.assertIn("resolved", data)

    def test_dry_run_install_linux(self):
        code, out, _ = self.run_cli("install", "nmap", "ffuf", "--platform", "ubuntu", "-n")
        self.assertEqual(code, 0)
        self.assertIn("apt-get install -y nmap ffuf", out)
        self.assertIn("would be installed", out)

    def test_dry_run_install_windows(self):
        code, out, _ = self.run_cli("install", "nmap", "--platform", "windows", "--source", "winget", "-n")
        self.assertEqual(code, 0)
        self.assertIn("winget install --id Insecure.Nmap", out)

    def test_dry_run_bundle(self):
        code, out, _ = self.run_cli("bundle", "starter", "--platform", "kali", "-n")
        self.assertEqual(code, 0)
        self.assertIn("apt-get install -y", out)
        self.assertIn("nmap", out)

    def test_verify_command(self):
        code, out, _ = self.run_cli("verify")
        self.assertEqual(code, 0)
        self.assertIn("catalog is valid", out)

    def test_stats_json(self):
        code, out, _ = self.run_cli("stats", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["tools"], len(omnicli.load_catalog().tools))
        self.assertEqual(len(data["platforms"]), 3)

    def test_export_json_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            code, _, _ = self.run_cli("export", "--format", "json", "--output", str(path), "--platform", "kali")
            self.assertEqual(code, 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["count"], len(omnicli.load_catalog().tools))
            self.assertEqual(data["platform"], "kali")
            self.assertTrue(data["tools"])

    def test_export_tsv(self):
        code, out, _ = self.run_cli("export", "--format", "tsv")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(len(lines), len(omnicli.load_catalog().tools) + 1)
        self.assertTrue(lines[0].startswith("id\tname\tcategory"))

    def test_unknown_tool_is_an_error(self):
        code, _, err = self.run_cli("info", "definitely-not-a-tool")
        self.assertEqual(code, 2)
        self.assertIn("unknown tool", err)

    def test_completion(self):
        for shell in ("bash", "zsh", "fish"):
            code, out, _ = self.run_cli("completion", shell)
            self.assertEqual(code, 0)
            self.assertIn("omnicli", out)

    def test_guard_refuses_wrong_host(self):
        with patch("omnicli.detect_platform", return_value=None):
            with self.assertRaises(omnicli.OmniError):
                omnicli.guard_platform("install", "ubuntu", False)
            omnicli.guard_platform("install", "ubuntu", True)

    def test_parser_accepts_global_options_after_command(self):
        parser = omnicli.build_parser()
        args = parser.parse_args(["install", "nmap", "--platform", "ubuntu", "-n"])
        self.assertEqual(args.platform, "ubuntu")
        self.assertTrue(args.dry_run)

    def test_parser_accepts_global_options_before_command(self):
        parser = omnicli.build_parser()
        args = parser.parse_args(["--platform", "ubuntu", "install", "nmap", "-n"])
        self.assertEqual(args.command, "install")
        self.assertEqual(args.platform, "ubuntu")
        self.assertTrue(args.dry_run)

    def test_main_accepts_global_options_before_command(self):
        code, out, _ = self.run_cli("--platform", "ubuntu", "install", "nmap", "-n")
        self.assertEqual(code, 0)
        self.assertIn("apt-get install -y nmap", out)


class PackagingTests(unittest.TestCase):
    """The installers and generated completion files are part of the interface."""

    def test_install_script_is_present_and_executable(self):
        script = ROOT / "install.sh"
        self.assertTrue(script.is_file())
        self.assertTrue(os.access(script, os.X_OK))

    @unittest.skipIf(os.name == "nt", "the shell installer is for Unix-like hosts")
    def test_install_script_has_valid_syntax(self):
        import shutil
        import subprocess

        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not available")
        result = subprocess.run(
            [bash, "-n", str(ROOT / "install.sh")],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipIf(os.name == "nt", "the shell installer is for Unix-like hosts")
    def test_install_script_round_trip(self):
        import shutil
        import subprocess

        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not available")
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp) / "prefix"
            install = subprocess.run(
                [bash, str(ROOT / "install.sh"), "--prefix", str(prefix), "--no-completion"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertEqual(install.returncode, 0, install.stderr)
            launcher = prefix / "bin" / "omnicli"
            self.assertTrue(launcher.is_file())
            self.assertTrue((prefix / "share" / "omnicli" / "catalog.psv").is_file())
            self.assertTrue((prefix / "share" / "omnicli" / "bundles.psv").is_file())
            env = dict(os.environ, OMNICLI_DATA=str(prefix / "share" / "omnicli"))
            version = subprocess.run(
                [str(launcher), "--version"],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            self.assertEqual(version.returncode, 0, version.stderr)
            verify = subprocess.run(
                [str(launcher), "verify"],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            self.assertEqual(verify.returncode, 0, verify.stderr)
            uninstall = subprocess.run(
                [bash, str(ROOT / "install.sh"), "--prefix", str(prefix), "--uninstall"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            self.assertEqual(uninstall.returncode, 0, uninstall.stderr)
            self.assertFalse(launcher.exists())
            self.assertFalse((prefix / "share" / "omnicli").exists())

    def test_install_script_refuses_unknown_option(self):
        import shutil
        import subprocess

        bash = shutil.which("bash")
        if not bash or os.name == "nt":
            self.skipTest("bash is not available")
        result = subprocess.run(
            [bash, str(ROOT / "install.sh"), "--definitely-not-an-option"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown option", result.stderr)

    def test_windows_installer_is_present(self):
        script = ROOT / "install.ps1"
        text = script.read_text(encoding="utf-8")
        for fragment in ("omnicli.cmd", "catalog.psv", "bundles.psv",
                         "SetEnvironmentVariable", "Uninstall"):
            self.assertIn(fragment, text)

    def test_completion_files_match_generator(self):
        expected = {
            "omnicli.bash": "bash",
            "_omnicli": "zsh",
            "omnicli.fish": "fish",
        }
        out = io.StringIO()
        with redirect_stdout(out):
            for filename, shell in expected.items():
                out.seek(0)
                out.truncate(0)
                code = omnicli.main(["completion", shell])
                self.assertEqual(code, 0)
                generated = out.getvalue()
                path = ROOT / "completion" / filename
                self.assertTrue(path.is_file(), path)
                self.assertEqual(path.read_text(encoding="utf-8"), generated, filename)



if __name__ == "__main__":
    unittest.main()
