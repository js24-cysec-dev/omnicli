#!/usr/bin/env python3
"""omnicli - one catalog, three platforms, every package manager.

A dependency-free package-manager front end for security tools and everyday
apps on Ubuntu, Kali Linux and Windows.

The catalog lives in catalog.psv next to this file (or in
$OMNICLI_DATA / $XDG_DATA_HOME/omnicli / %LOCALAPPDATA%\\omnicli).
Run `omnicli doctor` after installation to see which backends are available.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

VERSION = "1.0.0"
PROG = "omnicli"

PLATFORMS = ("ubuntu", "kali", "windows")
PLATFORM_COMMANDS = {"install", "remove", "update", "upgrade", "installed", "bundle"}
MUTATING_COMMANDS = {"install", "remove", "update", "upgrade", "bundle"}
SOURCE_KINDS = (
    "apt", "snap", "pipx", "go", "npm", "cargo", "gem",
    "winget", "choco", "scoop", "manual",
)

CATEGORY_ORDER = (
    "recon", "web", "network", "wireless", "exploitation", "credentials",
    "ad", "reversing", "forensics", "defense", "privacy", "cloudsec",
    "mobile", "hardware", "phishing", "metapackage",
    "browser", "communication", "development", "terminal", "container",
    "database", "media", "office", "utility", "virtualization", "gaming",
)

CATEGORY_LABELS = {
    "recon": "Reconnaissance and OSINT",
    "web": "Web application testing",
    "network": "Network capture, MITM and pivoting",
    "wireless": "Wi-Fi and radio",
    "exploitation": "Exploitation frameworks and pwn",
    "credentials": "Passwords, hashing and wordlists",
    "ad": "Active Directory",
    "reversing": "Reverse engineering and malware",
    "forensics": "DFIR and forensics",
    "defense": "Hardening, detection and response",
    "privacy": "Privacy, crypto and VPN",
    "cloudsec": "Cloud and container security",
    "mobile": "Mobile app security",
    "hardware": "Hardware, SDR, RFID and firmware",
    "phishing": "Social engineering and phishing",
    "metapackage": "Kali metapackages",
    "browser": "Web browsers",
    "communication": "Chat, mail and meetings",
    "development": "Editors, languages and build tools",
    "terminal": "Shells, prompts and terminal tools",
    "container": "Containers and Kubernetes",
    "database": "Databases and SQL clients",
    "media": "Audio, video and graphics",
    "office": "Documents, notes and reference",
    "utility": "Everyday utilities",
    "virtualization": "Virtual machines and images",
    "gaming": "Games and compatibility layers",
}

SECURITY_CATEGORIES = set(CATEGORY_ORDER[:16])
ID_RE = re.compile(r"^[a-z0-9][a-z0-9+._-]*$")

STYLES = {
    "lav": "38;2;208;188;255",
    "mint": "38;2;181;232;201",
    "blue": "38;2;168;199;250",
    "butter": "38;2;246;227;161",
    "rose": "38;2;242;184;181",
    "muted": "38;2;108;100;122",
    "bold": "1",
    "dim": "2",
}


class OmniError(Exception):
    """A user-facing error."""


class CatalogError(OmniError):
    """The catalog is missing or malformed."""


# ── model ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Source:
    kind: str
    value: str
    flag: str = ""

    def label(self) -> str:
        if self.kind == "manual":
            return "manual"
        return f"{self.kind}:{self.value}" + (f":{self.flag}" if self.flag else "")

    def raw(self) -> str:
        if self.kind == "manual":
            return "manual:" + self.value
        return self.label()


@dataclass(frozen=True)
class Tool:
    id: str
    name: str
    category: str
    summary: str
    command: str
    sources: Dict[str, Tuple[Source, ...]]
    homepage: str = ""
    notes: str = ""
    tags: str = ""

    def platforms(self) -> List[str]:
        return [p for p in PLATFORMS if self.sources.get(p)]


@dataclass(frozen=True)
class Bundle:
    name: str
    summary: str
    tools: Tuple[str, ...]


@dataclass
class Catalog:
    tools: List[Tool]
    bundles: Dict[str, Bundle]
    data_dir: Path
    by_id: Dict[str, Tool] = field(default_factory=dict)


@dataclass(frozen=True)
class Selection:
    tool: Tool
    source: Optional[Source]
    available: bool
    manual: bool
    issue: str = ""


# ── parsing ──────────────────────────────────────────────────────────────────

def parse_source(text: str) -> Source:
    text = text.strip()
    if not text:
        raise ValueError("empty source")
    kind, sep, rest = text.partition(":")
    if not sep or not rest:
        raise ValueError(f"invalid source {text!r}")
    if kind not in SOURCE_KINDS:
        raise ValueError(f"unknown source kind {kind!r}")
    if kind == "snap":
        value, _, flag = rest.partition(":")
        if flag and flag != "classic":
            raise ValueError(f"unknown snap flag {flag!r}")
        if not value:
            raise ValueError("empty snap package")
        return Source(kind, value, flag)
    if kind == "manual":
        if not (rest.startswith("http://") or rest.startswith("https://")):
            raise ValueError(f"manual source must be an http(s) URL: {rest!r}")
        return Source(kind, rest)
    return Source(kind, rest)


def parse_sources(cell: str) -> Tuple[Source, ...]:
    cell = cell.strip()
    if not cell or cell == "-":
        return ()
    return tuple(parse_source(part) for part in cell.split(";") if part.strip())


def data_candidates() -> List[Path]:
    out: List[Path] = []
    env = os.environ.get("OMNICLI_DATA")
    if env:
        out.append(Path(env).expanduser())
    here = Path(__file__).resolve().parent
    out.append(here)
    out.append(here / "data")
    out.append(here.parent / "share" / "omnicli")
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        out.append(Path(xdg).expanduser() / "omnicli")
    out.append(Path.home() / ".local" / "share" / "omnicli")
    localapp = os.environ.get("LOCALAPPDATA")
    if localapp:
        out.append(Path(localapp) / "omnicli")
    out.extend([Path("/usr/local/share/omnicli"), Path("/usr/share/omnicli")])
    seen: Set[str] = set()
    unique = []
    for path in out:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def find_data_dir() -> Path:
    env = os.environ.get("OMNICLI_DATA")
    if env:
        path = Path(env).expanduser()
        if not (path / "catalog.psv").is_file():
            raise CatalogError(f"OMNICLI_DATA={path} does not contain catalog.psv")
        return path
    for path in data_candidates():
        if (path / "catalog.psv").is_file():
            return path
    raise CatalogError(
        "catalog.psv not found; run install.sh/install.ps1 or set OMNICLI_DATA"
    )


def load_catalog() -> Catalog:
    data_dir = find_data_dir()
    path = data_dir / "catalog.psv"
    tools: List[Tool] = []
    by_id: Dict[str, Tool] = {}
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise CatalogError(f"cannot read {path}: {exc}") from exc

    header_seen = False
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        if not header_seen and line.startswith("id|name|category|"):
            header_seen = True
            continue
        fields = line.split("|")
        if len(fields) != 11:
            raise CatalogError(
                f"{path}:{lineno}: expected 11 pipe-separated fields, got {len(fields)}"
            )
        tool_id, name, category, summary, command, ubuntu, kali, windows, homepage, notes, tags = fields
        try:
            sources = {
                "ubuntu": parse_sources(ubuntu),
                "kali": parse_sources(kali),
                "windows": parse_sources(windows),
            }
        except ValueError as exc:
            raise CatalogError(f"{path}:{lineno}: {exc}") from exc
        if not tool_id or not name or not category or not summary or not command:
            raise CatalogError(f"{path}:{lineno}: id, name, category, summary and command are required")
        if tool_id in by_id:
            raise CatalogError(f"{path}:{lineno}: duplicate tool id {tool_id!r}")
        tool = Tool(tool_id, name, category, summary, command, sources, homepage, notes, tags)
        tools.append(tool)
        by_id[tool_id] = tool

    if not tools:
        raise CatalogError(f"{path}: catalog is empty")

    bundles: Dict[str, Bundle] = {}
    bundle_path = data_dir / "bundles.psv"
    if bundle_path.is_file():
        try:
            bundle_lines = bundle_path.read_text(encoding="utf-8-sig").splitlines()
        except OSError as exc:
            raise CatalogError(f"cannot read {bundle_path}: {exc}") from exc
        for lineno, line in enumerate(bundle_lines, 1):
            if not line.strip():
                continue
            if line.startswith("name|summary|tools"):
                continue
            fields = line.split("|")
            if len(fields) != 3:
                raise CatalogError(
                    f"{bundle_path}:{lineno}: expected name|summary|tools, got {len(fields)} fields"
                )
            name, summary, names = fields
            if not name or not summary:
                raise CatalogError(f"{bundle_path}:{lineno}: bundle name and summary are required")
            if name in bundles:
                raise CatalogError(f"{bundle_path}:{lineno}: duplicate bundle {name!r}")
            ids = tuple(names.split())
            bundles[name] = Bundle(name, summary, ids)

    return Catalog(tools=tools, bundles=bundles, data_dir=data_dir, by_id=by_id)


def find_tool(catalog: Catalog, key: str) -> Tool:
    needle = key.strip().lower()
    if needle in catalog.by_id:
        return catalog.by_id[needle]
    for tool in catalog.tools:
        if tool.name.lower() == needle:
            return tool
    for tool in catalog.tools:
        if tool.command.lower() == needle:
            return tool
    choices: List[str] = []
    for tool in catalog.tools:
        choices.extend([tool.id, tool.name])
    close = difflib.get_close_matches(key, choices, n=5, cutoff=0.55)
    hint = f"; did you mean: {', '.join(close)}" if close else ""
    raise OmniError(f"unknown tool {key!r}{hint}")


def resolve_tool_keys(catalog: Catalog, keys: Sequence[str]) -> List[str]:
    ids: List[str] = []
    for raw in keys:
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            tool = find_tool(catalog, part)
            if tool.id not in ids:
                ids.append(tool.id)
    return ids


def format_sources(sources: Sequence[Source]) -> str:
    return ";".join(s.raw() for s in sources) if sources else "-"


def display_sources(sources: Sequence[Source]) -> str:
    return ", ".join(s.label() for s in sources) if sources else "-"


# ── managers and UI ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ManagerSpec:
    label: str
    binary: str
    hint: str


MANAGERS = {
    "apt": ManagerSpec("APT", "apt-get", "sudo apt-get update && sudo apt-get install -y <package>"),
    "snap": ManagerSpec("Snap", "snap", "sudo apt-get install -y snapd"),
    "pipx": ManagerSpec("pipx", "pipx", "sudo apt-get install -y pipx && pipx ensurepath"),
    "go": ManagerSpec("Go", "go", "sudo apt-get install -y golang-go (or https://go.dev/dl/)"),
    "npm": ManagerSpec("npm", "npm", "sudo apt-get install -y nodejs npm (or use nvm)"),
    "cargo": ManagerSpec("Cargo", "cargo", "https://rustup.rs/"),
    "gem": ManagerSpec("RubyGems", "gem", "sudo apt-get install -y ruby ruby-dev"),
    "winget": ManagerSpec("winget", "winget", "Install App Installer from the Microsoft Store"),
    "choco": ManagerSpec("Chocolatey", "choco", "https://chocolatey.org/install"),
    "scoop": ManagerSpec("Scoop", "scoop", "https://scoop.sh"),
}


def manager_available(kind: str) -> bool:
    if kind == "manual":
        return True
    spec = MANAGERS.get(kind)
    return bool(spec and shutil.which(spec.binary))


def is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def color_enabled(mode: str) -> bool:
    if mode == "always":
        return True
    if mode == "never":
        return False
    return (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    )


class UI:
    def __init__(self, enabled: bool):
        self.enabled = enabled

    def paint(self, text: str, *styles: str) -> str:
        if not self.enabled or not styles:
            return text
        codes = ";".join(STYLES[s] for s in styles if s in STYLES)
        return f"\033[{codes}m{text}\033[0m" if codes else text

    def plain(self, text: str = "") -> None:
        print(text)

    def header(self, text: str) -> None:
        print(self.paint("▸ ", "lav") + self.paint(text, "bold"))

    def note(self, text: str) -> None:
        print(self.paint(text, "muted"))

    def ok(self, text: str) -> None:
        print(self.paint("✔ ", "mint") + text)

    def warn(self, text: str) -> None:
        print(self.paint("▲ ", "butter") + text, file=sys.stderr)

    def error(self, text: str) -> None:
        print(self.paint("✖ ", "rose") + text, file=sys.stderr)


def truncate(text: str, width: int) -> str:
    text = str(text).replace("\n", " ").replace("\t", " ")
    if width <= 3:
        return text[:width]
    return text if len(text) <= width else text[: width - 3] + "..."


def render_table(ui: UI, headers: Sequence[str], rows: Sequence[Sequence[str]], widths: Optional[Dict[int, int]] = None) -> None:
    if not rows:
        ui.note("(none)")
        return
    widths = widths or {}
    clean = [[str(c).replace("\n", " ").replace("\t", " ") for c in row] for row in rows]
    sizes: List[int] = []
    for i, header in enumerate(headers):
        size = max([len(header)] + [len(row[i]) for row in clean])
        if i in widths:
            size = min(size, widths[i])
        sizes.append(size)
    head = [truncate(h, sizes[i]).ljust(sizes[i]) for i, h in enumerate(headers)]
    print("  ".join(ui.paint(cell, "dim", "bold") for cell in head))
    for row in clean:
        print("  ".join(truncate(row[i], sizes[i]).ljust(sizes[i]) for i in range(len(headers))))


def print_json(data: object) -> None:
    json.dump(data, sys.stdout, indent=2, ensure_ascii=False)
    print()


def confirm(question: str, ui: UI) -> bool:
    if not sys.stdin.isatty():
        raise OmniError("confirmation needed but stdin is not a terminal; pass -y")
    try:
        answer = input(ui.paint(question + " [y/N] ", "butter"))
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


def detect_platform() -> Optional[str]:
    if os.name == "nt" or sys.platform.startswith("win"):
        return "windows"
    text = ""
    for candidate in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            text = Path(candidate).read_text(encoding="utf-8", errors="replace")
            break
        except OSError:
            continue
    if not text:
        return None
    values: Dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip("\"'")
    ident = values.get("ID", "").lower()
    like = values.get("ID_LIKE", "").lower().split()
    if ident == "kali" or "kali" in like:
        return "kali"
    if ident == "ubuntu" or "ubuntu" in like:
        return "ubuntu"
    return None


def require_platform(explicit: Optional[str]) -> str:
    if explicit:
        return explicit
    detected = detect_platform()
    if detected:
        return detected
    raise OmniError("unsupported host platform; pass --platform ubuntu|kali|windows")


def guard_platform(command: str, platform: str, dry_run: bool) -> None:
    """Refuse to touch the host when it is not the selected target."""
    if dry_run:
        return
    host = detect_platform()
    if host == platform:
        return
    if host is None:
        raise OmniError(
            f"this host is not Ubuntu, Kali or Windows; {command} can only be simulated here with -n"
        )
    raise OmniError(
        f"this host is {host}; cannot {command} for {platform} (use -n to simulate)"
    )


# ── source selection and installed detection ─────────────────────────────────

def select_source(tool: Tool, platform: str, override: Optional[str] = None, simulate: bool = False) -> Selection:
    sources = list(tool.sources.get(platform, ()))
    if not sources:
        return Selection(tool, None, False, False, f"not available on {platform}")
    if override:
        matches = [s for s in sources if s.kind == override]
        if not matches:
            return Selection(tool, None, False, False, f"no {override} source for {platform}")
        source = matches[0]
        if source.kind == "manual":
            return Selection(tool, source, True, True)
        if simulate or manager_available(source.kind):
            return Selection(tool, source, True, False)
        return Selection(tool, source, False, False, f"{MANAGERS[source.kind].label} not found")

    automated = [s for s in sources if s.kind != "manual"]
    if simulate and automated:
        return Selection(tool, automated[0], True, False)
    for source in automated:
        if manager_available(source.kind):
            return Selection(tool, source, True, False)
    manual = [s for s in sources if s.kind == "manual"]
    if manual:
        return Selection(tool, manual[0], True, True)
    source = automated[0]
    return Selection(
        tool, source, False, False, f"{MANAGERS[source.kind].label} not found"
    )


def go_bin_dirs() -> List[Path]:
    dirs: List[Path] = []
    gobin = os.environ.get("GOBIN")
    if gobin:
        dirs.append(Path(gobin).expanduser())
    dirs.append(Path.home() / "go" / "bin")
    return dirs


def go_binary_path(command: str) -> Optional[Path]:
    if not command or command == "-":
        return None
    names = [command]
    if os.name == "nt" and not Path(command).suffix:
        names.extend(command + ext for ext in (".exe", ".cmd", ".bat", ".ps1"))
    for directory in go_bin_dirs():
        for name in names:
            path = directory / name
            if path.is_file():
                return path
    return None


def extra_bin_dirs() -> List[Path]:
    dirs: List[Path] = []

    def add(path: Optional[str]) -> None:
        if path:
            dirs.append(Path(path).expanduser())

    add(os.environ.get("GOBIN"))
    add(os.environ.get("PIPX_BIN_DIR"))
    cargo_home = os.environ.get("CARGO_HOME")
    add(str(Path(cargo_home).expanduser() / "bin") if cargo_home else None)
    npm_prefix = os.environ.get("NPM_CONFIG_PREFIX")
    add(str(Path(npm_prefix).expanduser() / "bin") if npm_prefix else None)
    home = Path.home()
    add(str(home / "go" / "bin"))
    add(str(home / ".cargo" / "bin"))
    add(str(home / ".local" / "bin"))
    add(str(home / "bin"))
    for pattern in (".gem/ruby/*/bin", ".local/share/gem/ruby/*/bin"):
        try:
            dirs.extend(sorted(home.glob(pattern)))
        except OSError:
            pass
    seen: Set[str] = set()
    out: List[Path] = []
    for directory in dirs:
        key = str(directory)
        if key not in seen and directory.is_dir():
            seen.add(key)
            out.append(directory)
    return out


class InstalledIndex:
    """Lazy snapshot of packages and binaries installed on this machine."""

    def __init__(self, platform: str, tools: Sequence[Tool]):
        self.platform = platform
        self._sets: Dict[str, Set[str]] = {}
        self._loaded: Set[str] = set()
        self._extra_dirs = extra_bin_dirs()
        self._winget_ids: Set[str] = {
            source.value.lower()
            for tool in tools
            for sources in tool.sources.values()
            for source in sources
            if source.kind == "winget"
        }

    def _query(self, cmd: Sequence[str], timeout: int = 45) -> str:
        try:
            proc = subprocess.run(
                list(cmd),
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=timeout,
                check=False,
            )
            return proc.stdout or ""
        except (OSError, subprocess.SubprocessError):
            return ""

    def _load(self, kind: str) -> None:
        if kind in self._loaded:
            return
        self._loaded.add(kind)
        names: Set[str] = set()
        self._sets[kind] = names
        spec = MANAGERS.get(kind)
        if not spec or not shutil.which(spec.binary):
            return

        if kind == "apt":
            out = self._query(["dpkg-query", "-W", "-f=${db:Status-Abbrev} ${Package}\n"])
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0].startswith("ii"):
                    names.add(parts[1].split(":")[0])
        elif kind == "snap":
            out = self._query(["snap", "list"])
            for line in out.splitlines()[1:]:
                parts = line.split()
                if parts and parts[0] not in ("Name", "---"):
                    names.add(parts[0])
        elif kind == "pipx":
            out = self._query(["pipx", "list", "--short"])
            if not out.strip():
                out = self._query(["pipx", "list"])
            for line in out.splitlines():
                text = line.strip()
                if not text or text.startswith(("package ", "venvs", "-")):
                    continue
                name = text.split()[0]
                if name.lower() not in ("package", "venvs"):
                    names.add(name)
        elif kind == "npm":
            out = self._query(["npm", "ls", "-g", "--depth=0", "--json"], timeout=60)
            try:
                data = json.loads(out)
            except (ValueError, TypeError):
                data = {}
            for name in (data.get("dependencies") or {}):
                names.add(name)
        elif kind == "cargo":
            out = self._query(["cargo", "install", "--list"], timeout=60)
            for line in out.splitlines():
                text = line.strip()
                if not text or text.endswith(":") is False:
                    continue
                name = text.split()[0].rstrip(":")
                if name and name != "Installed":
                    names.add(name)
        elif kind == "gem":
            out = self._query(["gem", "list", "--local"], timeout=60)
            for line in out.splitlines():
                match = re.match(r"^([A-Za-z0-9_.+-]+) \(", line)
                if match:
                    names.add(match.group(1))
        elif kind == "winget":
            out = self._query(
                ["winget", "list", "--accept-source-agreements", "--disable-interactivity"],
                timeout=90,
            )
            for line in out.splitlines():
                for token in line.split():
                    if token.lower() in self._winget_ids:
                        names.add(token.lower())
        elif kind == "choco":
            out = self._query(["choco", "list", "--local-only", "--limit-output"], timeout=60)
            if not out.strip():
                out = self._query(["choco", "list", "-lo", "-r"], timeout=60)
            for line in out.splitlines():
                if "|" in line:
                    names.add(line.split("|", 1)[0].lower())
        elif kind == "scoop":
            out = self._query(["scoop", "list"], timeout=60)
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0] not in ("Name", "Installed", "---"):
                    names.add(parts[0].lower())

    def has_source(self, source: Source, tool: Tool) -> bool:
        if source.kind == "manual":
            return False
        if source.kind == "go":
            return go_binary_path(tool.command) is not None or self.command_found(tool.command)
        self._load(source.kind)
        names = self._sets.get(source.kind, set())
        value = source.value
        return value in names or value.lower() in names

    def command_found(self, command: str) -> bool:
        if not command or command == "-":
            return False
        if shutil.which(command):
            return True
        names = [command]
        if os.name == "nt" and not Path(command).suffix:
            names.extend(command + ext for ext in (".exe", ".cmd", ".bat", ".ps1"))
        for directory in self._extra_dirs:
            for name in names:
                if (directory / name).is_file():
                    return True
        return False


def selected_installed(selection: Selection, index: InstalledIndex) -> bool:
    if index.command_found(selection.tool.command):
        return True
    if selection.source and not selection.manual:
        return index.has_source(selection.source, selection.tool)
    return False


def installed_sources(tool: Tool, platform: str, index: InstalledIndex) -> List[Source]:
    return [
        source
        for source in tool.sources.get(platform, ())
        if source.kind != "manual" and index.has_source(source, tool)
    ]


def installed_tool_ids(catalog: Catalog, platform: str, index: InstalledIndex) -> List[str]:
    ids: List[str] = []
    for tool in sorted(catalog.tools, key=lambda t: (category_rank(t.category), t.name.lower())):
        if index.command_found(tool.command) or installed_sources(tool, platform, index):
            ids.append(tool.id)
    return ids


# ── execution and installs ───────────────────────────────────────────────────

def category_rank(category: str) -> int:
    try:
        return CATEGORY_ORDER.index(category)
    except ValueError:
        return len(CATEGORY_ORDER)


@dataclass
class Step:
    label: str
    tools: List[str] = field(default_factory=list)
    cmd: Optional[List[str]] = None
    admin: bool = False
    remove_path: Optional[Path] = None


class Runner:
    def __init__(self, ui: UI, dry_run: bool):
        self.ui = ui
        self.dry_run = dry_run
        self.root = is_root()
        self.sudo = shutil.which("sudo")

    def _with_admin(self, cmd: Sequence[str]) -> List[str]:
        cmd = list(cmd)
        if os.name == "nt" or self.root:
            return cmd
        if self.sudo:
            return [self.sudo] + cmd
        if self.dry_run:
            return ["sudo"] + cmd
        raise OmniError("this step needs root; run as root or install sudo")

    def run(self, step: Step) -> int:
        if step.remove_path is not None:
            path = step.remove_path
            self.ui.note(f"$ rm -f {path}")
            if self.dry_run:
                return 0
            try:
                path.unlink()
            except OSError as exc:
                self.ui.error(f"cannot remove {path}: {exc}")
                return 1
            return 0
        if not step.cmd:
            return 0
        cmd = self._with_admin(step.cmd) if step.admin else list(step.cmd)
        self.ui.note("$ " + shlex.join(cmd))
        if self.dry_run:
            return 0
        try:
            proc = subprocess.run(cmd, check=False)
        except FileNotFoundError:
            self.ui.error(f"command not found: {cmd[0]}")
            return 127
        except OSError as exc:
            self.ui.error(f"cannot run {cmd[0]}: {exc}")
            return 1
        if proc.returncode != 0:
            self.ui.error(f"command failed with status {proc.returncode}: {shlex.join(cmd)}")
        return proc.returncode


def build_install_steps(selections: Sequence[Selection]) -> List[Step]:
    steps: List[Step] = []
    apt_step: Optional[Step] = None
    apt_packages: Set[str] = set()
    for selection in selections:
        source = selection.source
        if source is None:
            continue
        kind = source.kind
        if kind == "apt":
            if apt_step is None:
                apt_step = Step("install apt packages", [], ["apt-get", "install", "-y"], True)
                steps.append(apt_step)
            if source.value not in apt_packages:
                apt_step.cmd.append(source.value)  # type: ignore[union-attr]
                apt_packages.add(source.value)
            apt_step.tools.append(selection.tool.id)
        elif kind == "snap":
            cmd = ["snap", "install", source.value]
            if source.flag == "classic":
                cmd.append("--classic")
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], cmd, True))
        elif kind == "pipx":
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["pipx", "install", source.value]))
        elif kind == "go":
            module = source.value if "@" in source.value else source.value + "@latest"
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["go", "install", module]))
        elif kind == "npm":
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["npm", "install", "-g", source.value]))
        elif kind == "cargo":
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["cargo", "install", source.value]))
        elif kind == "gem":
            cmd = ["gem", "install", source.value]
            if os.name != "nt" and not is_root():
                cmd.insert(2, "--user-install")
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], cmd))
        elif kind == "winget":
            cmd = [
                "winget", "install", "--id", source.value, "-e",
                "--accept-package-agreements", "--accept-source-agreements",
                "--disable-interactivity",
            ]
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], cmd))
        elif kind == "choco":
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["choco", "install", "-y", source.value]))
        elif kind == "scoop":
            steps.append(Step(f"install {selection.tool.id}", [selection.tool.id], ["scoop", "install", source.value]))
    return steps


def print_install_plan(
    selections: Sequence[Selection],
    actionable: Sequence[Selection],
    skipped: Sequence[Selection],
    manual: Sequence[Selection],
    unavailable: Sequence[Selection],
    platform: str,
    ui: UI,
) -> None:
    status: Dict[str, str] = {}
    for selection in actionable:
        status[selection.tool.id] = "install"
    for selection in skipped:
        status[selection.tool.id] = "skip (installed)"
    for selection in manual:
        status[selection.tool.id] = "manual"
    for selection in unavailable:
        reason = selection.issue or "unavailable"
        status[selection.tool.id] = f"unavailable: {reason}"
    rows = []
    for selection in selections:
        source = selection.source
        source_text = source.label() if source else "-"
        package = source.value if source else "-"
        rows.append([selection.tool.id, source_text, package, status.get(selection.tool.id, "-")])
    ui.header(f"Install plan · {platform}")
    render_table(ui, ("TOOL", "SOURCE", "PACKAGE", "STATUS"), rows, {1: 36, 2: 52, 3: 36})
    ui.plain()


def print_manual_instructions(manual: Sequence[Selection], ui: UI) -> None:
    if not manual:
        return
    ui.header("Manual steps")
    for selection in manual:
        source = selection.source
        url = source.value if source else selection.tool.homepage
        print(f"  {ui.paint(selection.tool.id, 'lav')}  {url}")
        if selection.tool.notes:
            ui.note(f"    {selection.tool.notes}")
    ui.plain()


def print_summary(
    verb: str,
    done: int,
    skipped: int,
    manual: int,
    unavailable: int,
    failures: int,
    dry_run: bool,
    ui: UI,
) -> None:
    bits: List[str] = []
    past = verb + "d" if verb.endswith("e") else verb + "ed"
    if dry_run:
        bits.append(f"{done} would be {past}")
    else:
        bits.append(f"{done} {past}")
    if skipped:
        bits.append(f"{skipped} skipped")
    if manual:
        bits.append(f"{manual} manual")
    if unavailable:
        bits.append(f"{unavailable} unavailable")
    if failures:
        bits.append(f"{failures} failed")
    text = " · ".join(bits)
    if failures:
        ui.warn(text)
    elif unavailable or manual:
        ui.warn(text)
    else:
        ui.ok(text)


def install_tools(
    tool_ids: Sequence[str],
    catalog: Catalog,
    ui: UI,
    platform: str,
    source_override: Optional[str],
    assume_yes: bool,
    dry_run: bool,
    force: bool,
) -> int:
    if not tool_ids:
        return 0
    simulate = dry_run and platform != detect_platform()
    selections = [
        select_source(catalog.by_id[tid], platform, source_override, simulate=simulate)
        for tid in tool_ids
    ]
    if simulate:
        ui.note(f"simulating {platform} from this host; package managers are not checked")
    index = InstalledIndex(platform, catalog.tools)
    actionable: List[Selection] = []
    skipped: List[Selection] = []
    manual: List[Selection] = []
    unavailable: List[Selection] = []
    for selection in selections:
        if selection.issue:
            unavailable.append(selection)
        elif not simulate and not force and selected_installed(selection, index):
            skipped.append(selection)
        elif selection.manual:
            manual.append(selection)
        elif not selection.available:
            unavailable.append(selection)
        else:
            actionable.append(selection)

    print_install_plan(selections, actionable, skipped, manual, unavailable, platform, ui)
    print_manual_instructions(manual, ui)

    if not actionable:
        print_summary("install", 0, len(skipped), len(manual), len(unavailable), 0, dry_run, ui)
        if dry_run:
            return 0
        if unavailable:
            return 3
        if manual:
            return 2
        return 0

    steps = build_install_steps(actionable)
    if dry_run:
        runner = Runner(ui, True)
        for step in steps:
            runner.run(step)
        print_summary("install", len(actionable), len(skipped), len(manual), len(unavailable), 0, True, ui)
        return 0

    if not assume_yes and not confirm(f"Install {len(actionable)} tool(s)?", ui):
        ui.note("cancelled")
        return 0

    runner = Runner(ui, False)
    failures = 0
    for step in steps:
        code = runner.run(step)
        if code != 0:
            failures += len(step.tools) or 1
    print_summary(
        "install",
        max(0, len(actionable) - failures),
        len(skipped),
        len(manual),
        len(unavailable),
        failures,
        False,
        ui,
    )
    if failures:
        return 1
    if unavailable:
        return 3
    if manual:
        return 2
    return 0


# ── removal ──────────────────────────────────────────────────────────────────

def build_remove_steps(selections: Sequence[Selection], purge: bool) -> List[Step]:
    steps: List[Step] = []
    apt_step: Optional[Step] = None
    apt_packages: Set[str] = set()
    snap_step: Optional[Step] = None
    snap_packages: Set[str] = set()
    for selection in selections:
        source = selection.source
        if source is None:
            continue
        kind = source.kind
        if kind == "apt":
            if apt_step is None:
                cmd = ["apt-get", "remove", "-y"]
                if purge:
                    cmd.insert(2, "--purge")
                apt_step = Step("remove apt packages", [], cmd, True)
                steps.append(apt_step)
            if source.value not in apt_packages:
                apt_step.cmd.append(source.value)  # type: ignore[union-attr]
                apt_packages.add(source.value)
            apt_step.tools.append(selection.tool.id)
        elif kind == "snap":
            if snap_step is None:
                snap_step = Step("remove snap packages", [], ["snap", "remove"], True)
                steps.append(snap_step)
            if source.value not in snap_packages:
                snap_step.cmd.append(source.value)  # type: ignore[union-attr]
                snap_packages.add(source.value)
            snap_step.tools.append(selection.tool.id)
        elif kind == "go":
            path = go_binary_path(selection.tool.command)
            if path is not None:
                steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], None, False, path))
        elif kind == "pipx":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["pipx", "uninstall", source.value]))
        elif kind == "npm":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["npm", "uninstall", "-g", source.value]))
        elif kind == "cargo":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["cargo", "uninstall", source.value]))
        elif kind == "gem":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["gem", "uninstall", "-x", "-a", source.value]))
        elif kind == "winget":
            steps.append(Step(
                f"remove {selection.tool.id}",
                [selection.tool.id],
                ["winget", "uninstall", "--id", source.value, "-e", "--disable-interactivity", "--accept-source-agreements"],
            ))
        elif kind == "choco":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["choco", "uninstall", "-y", source.value]))
        elif kind == "scoop":
            steps.append(Step(f"remove {selection.tool.id}", [selection.tool.id], ["scoop", "uninstall", source.value]))
    return steps


def remove_tools(
    tool_ids: Sequence[str],
    catalog: Catalog,
    ui: UI,
    platform: str,
    source_override: Optional[str],
    assume_yes: bool,
    dry_run: bool,
    purge: bool,
) -> int:
    if not tool_ids:
        return 0
    index = InstalledIndex(platform, catalog.tools)
    selections: List[Selection] = []
    not_installed: List[Tool] = []
    not_managed: List[Tool] = []
    for tid in tool_ids:
        tool = catalog.by_id[tid]
        candidates = [
            source for source in tool.sources.get(platform, ())
            if source.kind != "manual" and (source_override is None or source.kind == source_override)
        ]
        found = [source for source in candidates if index.has_source(source, tool)]
        if not found and source_override is None:
            if index.command_found(tool.command):
                not_managed.append(tool)
            else:
                not_installed.append(tool)
            continue
        if not found:
            not_installed.append(tool)
            continue
        chosen = found[0]
        if chosen.kind == "go" and go_binary_path(tool.command) is None:
            not_managed.append(tool)
            continue
        selections.append(Selection(tool, chosen, True, False))
        if len(found) > 1:
            ui.warn(f"{tool.id} is also installed via {', '.join(s.label() for s in found[1:])}")
    if not selections:
        if not_managed:
            ui.warn("found, but not managed by a catalog source: " + ", ".join(t.id for t in not_managed))
        if not_installed:
            ui.warn("not installed: " + ", ".join(t.id for t in not_installed))
        return 0 if dry_run else (3 if not_managed else 1)

    ui.header(f"Remove plan · {platform}")
    rows = [
        [selection.tool.id, selection.source.label() if selection.source else "-", selection.source.value if selection.source else "-", "remove"]
        for selection in selections
    ]
    render_table(ui, ("TOOL", "SOURCE", "PACKAGE", "STATUS"), rows, {1: 36, 2: 52})
    if not_managed:
        ui.warn("not managed by a catalog source: " + ", ".join(t.id for t in not_managed))
    if not_installed:
        ui.warn("not installed: " + ", ".join(t.id for t in not_installed))
    ui.plain()

    steps = build_remove_steps(selections, purge)
    if dry_run:
        runner = Runner(ui, True)
        for step in steps:
            runner.run(step)
        print_summary("remove", len(selections), 0, 0, 0, 0, True, ui)
        return 0
    if not assume_yes and not confirm(f"Remove {len(selections)} tool(s)?", ui):
        ui.note("cancelled")
        return 0

    runner = Runner(ui, False)
    failures = 0
    for step in steps:
        code = runner.run(step)
        if code != 0:
            failures += len(step.tools) or 1
    print_summary("remove", max(0, len(selections) - failures), 0, 0, 0, failures, False, ui)
    if failures:
        return 1
    return 3 if not_managed else 0


# ── upgrades and metadata refresh ────────────────────────────────────────────

def build_upgrade_steps(selections: Sequence[Selection]) -> List[Step]:
    steps: List[Step] = []
    apt_step: Optional[Step] = None
    apt_packages: Set[str] = set()
    snap_step: Optional[Step] = None
    snap_packages: Set[str] = set()
    for selection in selections:
        source = selection.source
        if source is None:
            continue
        kind = source.kind
        if kind == "apt":
            if apt_step is None:
                apt_step = Step("upgrade apt packages", [], ["apt-get", "install", "--only-upgrade", "-y"], True)
                steps.append(apt_step)
            if source.value not in apt_packages:
                apt_step.cmd.append(source.value)  # type: ignore[union-attr]
                apt_packages.add(source.value)
            apt_step.tools.append(selection.tool.id)
        elif kind == "snap":
            if snap_step is None:
                snap_step = Step("refresh snaps", [], ["snap", "refresh"], True)
                steps.append(snap_step)
            if source.value not in snap_packages:
                snap_step.cmd.append(source.value)  # type: ignore[union-attr]
                snap_packages.add(source.value)
            snap_step.tools.append(selection.tool.id)
        elif kind == "pipx":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["pipx", "upgrade", source.value]))
        elif kind == "go":
            module = source.value if "@" in source.value else source.value + "@latest"
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["go", "install", module]))
        elif kind == "npm":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["npm", "update", "-g", source.value]))
        elif kind == "cargo":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["cargo", "install", "--force", source.value]))
        elif kind == "gem":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["gem", "update", source.value]))
        elif kind == "winget":
            steps.append(Step(
                f"upgrade {selection.tool.id}",
                [selection.tool.id],
                ["winget", "upgrade", "--id", source.value, "-e", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"],
            ))
        elif kind == "choco":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["choco", "upgrade", "-y", source.value]))
        elif kind == "scoop":
            steps.append(Step(f"upgrade {selection.tool.id}", [selection.tool.id], ["scoop", "update", source.value]))
    return steps


def upgrade_tools(
    tool_ids: Sequence[str],
    catalog: Catalog,
    ui: UI,
    platform: str,
    source_override: Optional[str],
    assume_yes: bool,
    dry_run: bool,
) -> int:
    explicit = bool(tool_ids)
    if explicit:
        tools = [catalog.by_id[tid] for tid in tool_ids]
    else:
        tools = sorted(catalog.tools, key=lambda t: (category_rank(t.category), t.name.lower()))
    index = InstalledIndex(platform, catalog.tools)
    selections: List[Selection] = []
    not_installed: List[str] = []
    not_managed: List[str] = []
    for tool in tools:
        candidates = [
            source for source in tool.sources.get(platform, ())
            if source.kind != "manual" and (source_override is None or source.kind == source_override)
        ]
        found = [source for source in candidates if index.has_source(source, tool)]
        if not found:
            if explicit:
                if index.command_found(tool.command):
                    not_managed.append(tool.id)
                else:
                    not_installed.append(tool.id)
            continue
        selections.append(Selection(tool, found[0], True, False))
        if len(found) > 1:
            ui.warn(f"{tool.id} is also installed via {', '.join(s.label() for s in found[1:])}")
    if not selections:
        if not_managed:
            ui.warn("found, but not managed by a catalog source: " + ", ".join(not_managed))
        if not_installed:
            ui.warn("not installed: " + ", ".join(not_installed))
        ui.note("nothing to upgrade")
        return 0

    ui.header(f"Upgrade plan · {platform}")
    rows = [
        [selection.tool.id, selection.source.label() if selection.source else "-", selection.source.value if selection.source else "-", "upgrade"]
        for selection in selections
    ]
    render_table(ui, ("TOOL", "SOURCE", "PACKAGE", "STATUS"), rows, {1: 36, 2: 52})
    if not_managed:
        ui.warn("found, but not managed by a catalog source: " + ", ".join(not_managed))
    if not_installed:
        ui.warn("not installed: " + ", ".join(not_installed))
    ui.plain()

    steps = build_upgrade_steps(selections)
    if dry_run:
        runner = Runner(ui, True)
        for step in steps:
            runner.run(step)
        print_summary("upgrade", len(selections), 0, 0, 0, 0, True, ui)
        return 0
    if not assume_yes and not confirm(f"Upgrade {len(selections)} tool(s)?", ui):
        ui.note("cancelled")
        return 0

    runner = Runner(ui, False)
    failures = 0
    for step in steps:
        code = runner.run(step)
        if code != 0:
            failures += len(step.tools) or 1
    print_summary("upgrade", max(0, len(selections) - failures), 0, 0, 0, failures, False, ui)
    if failures:
        return 1
    return 3 if not_managed else 0


def refresh_metadata(ui: UI, platform: str, dry_run: bool) -> int:
    simulate = dry_run and platform != detect_platform()
    steps: List[Step] = []
    if platform in ("ubuntu", "kali"):
        if simulate or manager_available("apt"):
            steps.append(Step("refresh apt metadata", [], ["apt-get", "update"], True))
    elif platform == "windows":
        if simulate or manager_available("winget"):
            steps.append(Step("refresh winget sources", [], ["winget", "source", "update"]))
        if simulate or manager_available("scoop"):
            steps.append(Step("refresh scoop buckets", [], ["scoop", "update"]))
    if not steps:
        ui.warn(f"no supported package manager found for {platform}; nothing to refresh")
        return 3
    ui.header(f"Refresh package metadata · {platform}")
    if simulate:
        ui.note(f"simulating {platform} from this host; package managers are not checked")
    ui.note("this updates indexes only; it does not upgrade installed tools")
    ui.plain()
    runner = Runner(ui, dry_run)
    failures = 0
    for step in steps:
        if runner.run(step) != 0:
            failures += 1
    if failures:
        return 1
    if dry_run:
        ui.ok("dry-run: no changes made")
    else:
        ui.ok("package metadata refreshed")
    return 0


# ── interactive picker and top-level commands ────────────────────────────────

FZF_COLORS = (
    "fg:#E6E0E9,bg:#141218,hl:#D0BCFF,fg+:#FFFFFF,bg+:#2B2930,hl+:#EADDFF,"
    "info:#F6E3A1,prompt:#D0BCFF,pointer:#D0BCFF,marker:#F6E3A1,"
    "spinner:#B5E8C9,header:#A8C7FA,border:#49454F"
)


def plain_select(items: Sequence[Tuple[str, str]], multi: bool, prompt: str, ui: UI) -> List[str]:
    if not sys.stdin.isatty():
        raise OmniError("no tools specified and stdin is not a terminal")
    ui.header(prompt)
    try:
        needle = input(ui.paint("filter (blank for all): ", "butter")).strip().lower()
    except EOFError:
        return []
    matches = [(key, text) for key, text in items if not needle or needle in text.lower()]
    if not matches:
        ui.warn("no matches")
        return []
    shown = matches[:80]
    for index, (_, text) in enumerate(shown, 1):
        print(f"  {index:3}  {text}")
    if len(matches) > len(shown):
        ui.note(f"  ... {len(matches) - len(shown)} more; refine the filter to see them")
    try:
        raw = input(ui.paint("select numbers (e.g. 1,3-5; blank cancels): ", "butter")).strip()
    except EOFError:
        return []
    if not raw:
        return []
    chosen: List[str] = []
    for part in raw.replace(" ", "").split(","):
        if not part:
            continue
        try:
            if "-" in part:
                start_text, end_text = part.split("-", 1)
                start, end = int(start_text), int(end_text)
                indices = range(start, end + 1)
            else:
                indices = [int(part)]
        except ValueError:
            ui.warn(f"ignoring invalid selection {part!r}")
            continue
        for number in indices:
            if 1 <= number <= len(shown):
                key = shown[number - 1][0]
                if key not in chosen:
                    chosen.append(key)
    if not multi:
        return chosen[:1]
    return chosen


def fzf_select(items: Sequence[Tuple[str, str]], multi: bool, prompt: str, ui: UI) -> List[str]:
    if not sys.stdin.isatty():
        raise OmniError("no tools specified and stdin is not a terminal")
    fzf = shutil.which("fzf")
    if not fzf:
        return plain_select(items, multi, prompt, ui)
    args = [
        fzf, "--reverse", "--height=85%", "--border=rounded", "--info=inline",
        "--delimiter", "\t", "--with-nth", "2..", "--prompt", prompt,
        "--pointer", "▶", "--marker", "●", "--color", FZF_COLORS,
    ]
    if multi:
        args.append("--multi")
    payload = "\n".join(f"{key}\t{text}" for key, text in items)
    try:
        proc = subprocess.run(args, input=payload, text=True, stdout=subprocess.PIPE, check=False)
    except OSError as exc:
        ui.warn(f"fzf failed ({exc}); falling back to the plain picker")
        return plain_select(items, multi, prompt, ui)
    if proc.returncode not in (0, 130):
        ui.warn(f"fzf exited with status {proc.returncode}")
        return []
    return [line.split("\t", 1)[0] for line in proc.stdout.splitlines() if line.strip()]


def catalog_picker_items(tools: Sequence[Tool]) -> List[Tuple[str, str]]:
    ordered = sorted(tools, key=lambda t: (category_rank(t.category), t.name.lower()))
    return [(tool.id, f"{tool.id}  {tool.name}  [{tool.category}]  {tool.summary}") for tool in ordered]


def pick_catalog_tools(catalog: Catalog, ui: UI, prompt: str = "install > ") -> List[str]:
    return fzf_select(catalog_picker_items(catalog.tools), True, prompt, ui)


def pick_installed_tools(catalog: Catalog, platform: str, ui: UI) -> List[str]:
    index = InstalledIndex(platform, catalog.tools)
    ids = installed_tool_ids(catalog, platform, index)
    if not ids:
        ui.warn("no installed catalog tools detected")
        return []
    items = []
    for tid in ids:
        tool = catalog.by_id[tid]
        items.append((tid, f"{tid}  {tool.name}  [{tool.category}]  {tool.summary}"))
    return fzf_select(items, True, "remove > ", ui)


def pick_bundle(catalog: Catalog, ui: UI) -> Optional[str]:
    if not catalog.bundles:
        ui.warn("no bundles found")
        return None
    items = [
        (name, f"{name}  ({len(bundle.tools)} tools)  {bundle.summary}")
        for name, bundle in sorted(catalog.bundles.items())
    ]
    chosen = fzf_select(items, False, "bundle > ", ui)
    return chosen[0] if chosen else None


def cmd_install(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    if args.tools:
        tool_ids = resolve_tool_keys(catalog, args.tools)
    else:
        tool_ids = pick_catalog_tools(catalog, ui)
    if not tool_ids:
        ui.note("nothing selected")
        return 0
    return install_tools(
        tool_ids, catalog, ui, platform, args.source, args.yes, args.dry_run, args.force
    )


def cmd_remove(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    if args.tools:
        tool_ids = resolve_tool_keys(catalog, args.tools)
    else:
        tool_ids = pick_installed_tools(catalog, platform, ui)
    if not tool_ids:
        ui.note("nothing selected")
        return 0
    return remove_tools(
        tool_ids, catalog, ui, platform, args.source, args.yes, args.dry_run, args.purge
    )


def cmd_bundle(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    name = args.name
    if not name:
        name = pick_bundle(catalog, ui)
        if not name:
            ui.note("nothing selected")
            return 0
    if name not in catalog.bundles:
        close = difflib.get_close_matches(name, catalog.bundles, n=5, cutoff=0.5)
        hint = f"; did you mean: {', '.join(close)}" if close else ""
        raise OmniError(f"unknown bundle {name!r}{hint}")
    bundle = catalog.bundles[name]
    known = [tid for tid in bundle.tools if tid in catalog.by_id]
    unknown = [tid for tid in bundle.tools if tid not in catalog.by_id]
    if unknown:
        ui.warn("bundle references unknown tools: " + ", ".join(unknown))
    if not known:
        ui.error(f"bundle {name!r} has no usable tools")
        return 1
    ui.header(f"Bundle · {name}")
    ui.note(bundle.summary)
    ui.plain()
    return install_tools(
        known, catalog, ui, platform, args.source, args.yes, args.dry_run, args.force
    )


def cmd_upgrade(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    tool_ids = resolve_tool_keys(catalog, args.tools) if args.tools else []
    return upgrade_tools(
        tool_ids, catalog, ui, platform, args.source, args.yes, args.dry_run
    )


def cmd_update(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    return refresh_metadata(ui, platform, args.dry_run)


# ── catalog queries ──────────────────────────────────────────────────────────

def tool_dict(
    tool: Tool,
    resolved: Optional[Selection] = None,
    command_found: Optional[bool] = None,
) -> Dict[str, object]:
    data: Dict[str, object] = {
        "id": tool.id,
        "name": tool.name,
        "category": tool.category,
        "summary": tool.summary,
        "command": tool.command,
        "homepage": tool.homepage,
        "notes": tool.notes,
        "tags": [tag for tag in tool.tags.split(",") if tag],
        "sources": {
            platform: [
                {"kind": source.kind, "value": source.value, "flag": source.flag}
                for source in tool.sources.get(platform, ())
            ]
            for platform in PLATFORMS
        },
    }
    if resolved is not None:
        data["resolved"] = {
            "kind": resolved.source.kind if resolved.source else None,
            "value": resolved.source.value if resolved.source else None,
            "flag": resolved.source.flag if resolved.source else None,
            "available": resolved.available,
            "manual": resolved.manual,
            "issue": resolved.issue,
        }
    if command_found is not None:
        data["command_found"] = command_found
    return data


def require_category(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    if name not in CATEGORY_LABELS:
        close = difflib.get_close_matches(name, list(CATEGORY_LABELS), n=5, cutoff=0.5)
        hint = f"; did you mean: {', '.join(close)}" if close else ""
        raise OmniError(f"unknown category {name!r}{hint}")
    return name


def cmd_search(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: Optional[str]) -> int:
    category = require_category(args.category)
    terms = [term.lower() for term in args.terms if term]
    matches: List[Tool] = []
    for tool in catalog.tools:
        if category and tool.category != category:
            continue
        haystack = " ".join(
            [tool.id, tool.name, tool.category, tool.summary, tool.command, tool.tags, tool.notes]
        ).lower()
        if all(term in haystack for term in terms):
            matches.append(tool)
    matches.sort(key=lambda t: (category_rank(t.category), t.name.lower()))
    if args.limit:
        matches = matches[: args.limit]
    if args.json:
        print_json([
            tool_dict(tool, select_source(tool, platform) if platform else None)
            for tool in matches
        ])
        return 0 if matches else 1
    if not matches:
        ui.warn("no matches")
        return 1
    ui.header(f"Search · {len(matches)} result(s)")
    rows = [[t.id, t.name, t.category, t.summary] for t in matches]
    render_table(ui, ("ID", "NAME", "CATEGORY", "SUMMARY"), rows, {0: 22, 1: 28, 2: 14, 3: 62})
    ui.plain()
    return 0


def cmd_list(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: Optional[str]) -> int:
    category = require_category(args.category or args.category_pos)
    tools = list(catalog.tools)
    if category:
        tools = [tool for tool in tools if tool.category == category]
    if args.tag:
        needle = args.tag.lower()
        tools = [tool for tool in tools if needle in tool.tags.lower()]
    index: Optional[InstalledIndex] = None
    if args.installed:
        if not platform:
            raise OmniError("--installed needs a platform; pass --platform")
        index = InstalledIndex(platform, catalog.tools)
        tools = [
            tool for tool in tools
            if index.command_found(tool.command) or installed_sources(tool, platform, index)
        ]
    tools.sort(key=lambda t: (category_rank(t.category), t.name.lower()))
    if args.ids:
        for tool in tools:
            print(tool.id)
        return 0
    if args.json:
        print_json([
            tool_dict(
                tool,
                select_source(tool, platform) if platform else None,
                index.command_found(tool.command) if index else None,
            )
            for tool in tools
        ])
        return 0
    if not tools:
        ui.warn("no tools matched")
        return 1
    rows = []
    for tool in tools:
        kinds = sorted({source.kind for source in tool.sources.get(platform, ())}) if platform else sorted({
            source.kind for sources in tool.sources.values() for source in sources
        })
        rows.append([tool.id, tool.name, tool.category, tool.command, ",".join(kinds) or "-"])
    ui.header(f"Catalog · {len(tools)} tool(s)")
    render_table(ui, ("ID", "NAME", "CATEGORY", "COMMAND", "BACKENDS"), rows, {0: 22, 1: 28, 2: 14, 3: 26, 4: 34})
    ui.plain()
    return 0


def cmd_categories(args: argparse.Namespace, catalog: Catalog, ui: UI) -> int:
    counts: Dict[str, int] = {}
    for tool in catalog.tools:
        counts[tool.category] = counts.get(tool.category, 0) + 1
    data = [
        {
            "category": category,
            "description": CATEGORY_LABELS.get(category, ""),
            "group": "meta" if category == "metapackage" else ("security" if category in SECURITY_CATEGORIES else "general"),
            "tools": counts.get(category, 0),
        }
        for category in CATEGORY_ORDER
        if counts.get(category)
    ]
    if args.json:
        print_json(data)
        return 0
    rows = [[item["group"], item["category"], str(item["tools"]), item["description"]] for item in data]
    ui.header(f"Categories · {len(data)}")
    render_table(ui, ("GROUP", "CATEGORY", "TOOLS", "DESCRIPTION"), rows, {0: 9, 1: 16, 2: 7, 3: 48})
    ui.plain()
    return 0


def cmd_info(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: Optional[str]) -> int:
    tool = find_tool(catalog, args.tool)
    query_platform = platform or (detect_platform() or "ubuntu")
    index = InstalledIndex(query_platform, catalog.tools)
    found = index.command_found(tool.command)
    package_sources = installed_sources(tool, query_platform, index)
    installed = found or bool(package_sources)
    resolved = select_source(tool, platform) if platform else None
    if args.json:
        print_json(tool_dict(tool, resolved, found))
        return 0
    ui.header(f"{tool.name} · {tool.id}")
    print(f"  category   {tool.category}  ({CATEGORY_LABELS.get(tool.category, 'uncategorised')})")
    print(f"  summary    {tool.summary}")
    print(f"  command    {tool.command}")
    if tool.homepage:
        print(f"  homepage   {tool.homepage}")
    if tool.tags:
        print(f"  tags       {tool.tags.replace(',', ', ')}")
    if tool.notes:
        print(f"  notes      {tool.notes}")
    detail = f" ({', '.join(source.label() for source in package_sources)})" if package_sources else ""
    print(f"  installed  {'yes' if installed else 'no'}{detail}")
    print()
    ui.header("Platform sources")
    for name in PLATFORMS:
        sources = tool.sources.get(name, ())
        text = display_sources(sources)
        marker = "*" if name == platform else " "
        print(f"  {marker} {name:8} {text}")
    if resolved:
        if resolved.issue:
            ui.warn(f"resolved on {platform}: {resolved.issue}")
        elif resolved.manual:
            ui.note(f"resolved on {platform}: manual -> {resolved.source.value if resolved.source else '-'}")
        else:
            ui.ok(f"resolved on {platform}: {resolved.source.label() if resolved.source else '-'}")
    else:
        ui.note("pass --platform ubuntu|kali|windows to resolve a backend")
    print()
    ui.note(f"install with: {PROG} install {tool.id}")
    return 0


def cmd_bundles(args: argparse.Namespace, catalog: Catalog, ui: UI) -> int:
    bundles = [catalog.bundles[name] for name in sorted(catalog.bundles)]
    if args.ids:
        for bundle in bundles:
            print(bundle.name)
        return 0
    if args.json:
        print_json([
            {"name": b.name, "summary": b.summary, "tools": list(b.tools), "count": len(b.tools)}
            for b in bundles
        ])
        return 0
    if not bundles:
        ui.warn("no bundles found")
        return 1
    rows = [[b.name, str(len(b.tools)), b.summary] for b in bundles]
    ui.header(f"Bundles · {len(bundles)}")
    render_table(ui, ("NAME", "TOOLS", "SUMMARY"), rows, {0: 18, 1: 6, 2: 76})
    ui.plain()
    ui.note(f"install one with: {PROG} bundle <name>")
    return 0


def cmd_installed(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: str) -> int:
    category = require_category(args.category)
    host = detect_platform()
    if host and host != platform:
        ui.warn(f"this host is {host}; installed detection reflects the local machine, not {platform}")
    elif host is None:
        ui.warn("host is not Ubuntu, Kali or Windows; showing commands visible on this machine")
    index = InstalledIndex(platform, catalog.tools)
    rows: List[Tuple[Tool, List[Source], bool]] = []
    for tool in sorted(catalog.tools, key=lambda t: (category_rank(t.category), t.name.lower())):
        if category and tool.category != category:
            continue
        sources = installed_sources(tool, platform, index)
        found = index.command_found(tool.command)
        if sources or found:
            rows.append((tool, sources, found))
    if args.json:
        data = []
        for tool, sources, found in rows:
            entry = tool_dict(tool)
            entry["installed_sources"] = [
                {"kind": source.kind, "value": source.value, "flag": source.flag}
                for source in sources
            ]
            entry["command_found"] = found
            data.append(entry)
        print_json(data)
        return 0
    if not rows:
        ui.note("no installed catalog tools detected")
        return 0
    table = []
    for tool, sources, found in rows:
        source_text = ", ".join(source.label() for source in sources) if sources else "command only"
        table.append([tool.id, tool.name, tool.category, source_text])
    ui.header(f"Installed catalog tools · {len(rows)} · {platform}")
    render_table(ui, ("ID", "NAME", "CATEGORY", "SOURCE"), table, {0: 22, 1: 28, 2: 14, 3: 54})
    ui.plain()
    return 0


# ── stats, export and verification ───────────────────────────────────────────

def platform_breakdown(catalog: Catalog) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for platform in PLATFORMS:
        kinds: Dict[str, int] = {}
        automated = manual_only = none = 0
        for tool in catalog.tools:
            sources = tool.sources.get(platform, ())
            for source in sources:
                kinds[source.kind] = kinds.get(source.kind, 0) + 1
            if any(source.kind != "manual" for source in sources):
                automated += 1
            elif sources:
                manual_only += 1
            else:
                none += 1
        out.append({
            "platform": platform,
            "with_package_source": automated,
            "manual_only": manual_only,
            "unavailable": none,
            "sources": kinds,
        })
    return out


def cmd_stats(args: argparse.Namespace, catalog: Catalog, ui: UI) -> int:
    counts: Dict[str, int] = {}
    for tool in catalog.tools:
        counts[tool.category] = counts.get(tool.category, 0) + 1
    breakdown = platform_breakdown(catalog)
    if args.json:
        print_json({
            "tools": len(catalog.tools),
            "bundles": len(catalog.bundles),
            "categories": counts,
            "platforms": breakdown,
        })
        return 0
    ui.header(f"Catalog · {len(catalog.tools)} tools · {len(catalog.bundles)} bundles · {len(counts)} categories")
    ui.plain()
    rows = [[item["platform"], str(item["with_package_source"]), str(item["manual_only"]), str(item["unavailable"])] for item in breakdown]
    render_table(ui, ("PLATFORM", "AUTOMATED", "MANUAL ONLY", "UNAVAILABLE"), rows)
    ui.plain()
    rows = [[category, str(counts[category])] for category in CATEGORY_ORDER if counts.get(category)]
    render_table(ui, ("CATEGORY", "TOOLS"), rows)
    ui.plain()
    return 0


def export_payload(catalog: Catalog, platform: Optional[str]) -> Dict[str, object]:
    tools = []
    for tool in sorted(catalog.tools, key=lambda t: (category_rank(t.category), t.name.lower())):
        resolved = select_source(tool, platform) if platform else None
        tools.append(tool_dict(tool, resolved))
    bundles = [
        {"name": b.name, "summary": b.summary, "tools": list(b.tools)}
        for b in sorted(catalog.bundles.values(), key=lambda b: b.name)
    ]
    return {
        "generator": f"{PROG} {VERSION}",
        "platform": platform,
        "count": len(tools),
        "bundles": bundles,
        "tools": tools,
    }


def cmd_export(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: Optional[str]) -> int:
    payload = export_payload(catalog, platform)
    output = args.output
    if args.format == "json":
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        if output and output != "-":
            path = Path(output).expanduser()
            if not path.parent.exists():
                raise OmniError(f"output directory does not exist: {path.parent}")
            path.write_text(text, encoding="utf-8")
            ui.ok(f"wrote {path}")
        else:
            sys.stdout.write(text)
        return 0

    headers = [
        "id", "name", "category", "summary", "command", "homepage", "notes", "tags",
        "ubuntu", "kali", "windows", "resolved_kind", "resolved_package", "resolved_available",
    ]
    rows = []
    for tool in sorted(catalog.tools, key=lambda t: (category_rank(t.category), t.name.lower())):
        resolved = select_source(tool, platform) if platform else None
        rows.append([
            tool.id, tool.name, tool.category, tool.summary, tool.command,
            tool.homepage, tool.notes, tool.tags,
            format_sources(tool.sources.get("ubuntu", ())),
            format_sources(tool.sources.get("kali", ())),
            format_sources(tool.sources.get("windows", ())),
            resolved.source.kind if resolved and resolved.source else "",
            resolved.source.value if resolved and resolved.source else "",
            "yes" if resolved and resolved.available else "no",
        ])
    if args.format == "tsv":
        lines = ["\t".join(headers)] + ["\t".join(row) for row in rows]
        text = "\n".join(lines) + "\n"
        if output and output != "-":
            path = Path(output).expanduser()
            if not path.parent.exists():
                raise OmniError(f"output directory does not exist: {path.parent}")
            path.write_text(text, encoding="utf-8")
            ui.ok(f"wrote {path}")
        else:
            sys.stdout.write(text)
        return 0

    if output and output != "-":
        path = Path(output).expanduser()
        if not path.parent.exists():
            raise OmniError(f"output directory does not exist: {path.parent}")
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)
        ui.ok(f"wrote {path}")
    else:
        writer = csv.writer(sys.stdout)
        writer.writerow(headers)
        writer.writerows(rows)
    return 0


def verify_catalog(catalog: Catalog, apt_index_path: Optional[str] = None) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    seen: Set[str] = set()
    for tool in catalog.tools:
        if not ID_RE.match(tool.id):
            errors.append(f"invalid tool id {tool.id!r}")
        if tool.id in seen:
            errors.append(f"duplicate tool id {tool.id!r}")
        seen.add(tool.id)
        if tool.category not in CATEGORY_LABELS:
            warnings.append(f"{tool.id}: unknown category {tool.category!r}")
        if not any(tool.sources.values()):
            warnings.append(f"{tool.id}: no sources for any platform")
        if tool.homepage and not tool.homepage.startswith(("http://", "https://")):
            warnings.append(f"{tool.id}: homepage is not an http(s) URL")
        for platform in PLATFORMS:
            for source in tool.sources.get(platform, ()):
                if not source.value:
                    errors.append(f"{tool.id}/{platform}: empty {source.kind} source")
                if source.kind == "manual" and not source.value.startswith(("http://", "https://")):
                    errors.append(f"{tool.id}/{platform}: manual source is not a URL")
                if source.kind == "snap" and source.flag not in ("", "classic"):
                    errors.append(f"{tool.id}/{platform}: invalid snap flag {source.flag!r}")
                if source.kind not in MANAGERS and source.kind != "manual":
                    errors.append(f"{tool.id}/{platform}: unknown source kind {source.kind!r}")
    for name, bundle in catalog.bundles.items():
        if not bundle.tools:
            warnings.append(f"bundle {name}: empty tool list")
        duplicates = sorted({tid for tid in bundle.tools if bundle.tools.count(tid) > 1})
        if duplicates:
            warnings.append(f"bundle {name}: duplicate tools {', '.join(duplicates)}")
        for tid in bundle.tools:
            if tid not in catalog.by_id:
                errors.append(f"bundle {name}: unknown tool {tid!r}")

    if apt_index_path:
        try:
            data = json.loads(Path(apt_index_path).expanduser().read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise OmniError(f"cannot read apt index {apt_index_path}: {exc}") from exc
        for platform in ("ubuntu", "kali"):
            names = data.get(platform)
            if not isinstance(names, dict):
                errors.append(f"apt index has no {platform!r} package map")
                continue
            for tool in catalog.tools:
                for source in tool.sources.get(platform, ()):
                    if source.kind == "apt" and source.value not in names:
                        errors.append(f"{tool.id}/{platform}: apt package {source.value!r} not in index")
    return errors, warnings


def cmd_verify(args: argparse.Namespace, catalog: Catalog, ui: UI) -> int:
    errors, warnings = verify_catalog(catalog, args.apt_index)
    strict_failure = bool(args.strict and warnings)
    if args.json:
        print_json({
            "ok": not errors and not strict_failure,
            "errors": errors,
            "warnings": warnings,
            "tools": len(catalog.tools),
            "bundles": len(catalog.bundles),
        })
        return 1 if errors or strict_failure else 0
    ui.header(f"Verify catalog · {len(catalog.tools)} tools · {len(catalog.bundles)} bundles")
    for message in errors:
        ui.error(message)
    for message in warnings:
        ui.warn(message)
    if not errors and not warnings:
        ui.ok("catalog is valid")
    elif not errors:
        ui.ok(f"catalog is valid with {len(warnings)} warning(s)")
    else:
        ui.error(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors or strict_failure else 0


# ── doctor and shell completion ──────────────────────────────────────────────

def path_entries() -> List[Path]:
    return [Path(part).expanduser() for part in os.environ.get("PATH", "").split(os.pathsep) if part]


def path_contains(directory: Path) -> bool:
    target = str(directory)
    return any(str(entry) == target for entry in path_entries())


def cmd_doctor(args: argparse.Namespace, catalog: Catalog, ui: UI) -> int:
    host = detect_platform()
    target = args.platform or host
    errors, warnings = verify_catalog(catalog)
    managers = []
    for kind, spec in MANAGERS.items():
        found = shutil.which(spec.binary)
        managers.append({
            "kind": kind,
            "label": spec.label,
            "binary": spec.binary,
            "path": found or "",
            "available": bool(found),
            "hint": spec.hint,
        })
    fzf_path = shutil.which("fzf")
    paths = []
    for label, directory in (
        ("pipx/go/cargo user bins", Path.home() / ".local" / "bin"),
        ("Go bin", Path.home() / "go" / "bin"),
        ("Cargo bin", Path.home() / ".cargo" / "bin"),
    ):
        paths.append({"label": label, "path": str(directory), "exists": directory.is_dir(), "on_path": path_contains(directory)})
    suggestions: List[str] = []
    if target:
        used = sorted({
            source.kind
            for tool in catalog.tools
            for source in tool.sources.get(target, ())
            if source.kind != "manual"
        })
        for kind in used:
            if not manager_available(kind):
                suggestions.append(f"{kind}: {MANAGERS[kind].hint}")
    else:
        suggestions.append("macOS/other host detected: pass --platform ubuntu|kali|windows to inspect a target")
    if not fzf_path:
        suggestions.append("fzf: install it for the interactive picker (https://github.com/junegunn/fzf)")
    if errors:
        suggestions.append("run `omnicli verify` for details")

    if args.json:
        print_json({
            "host_platform": host,
            "target_platform": target,
            "python": sys.version.split()[0],
            "catalog": str(catalog.data_dir),
            "tools": len(catalog.tools),
            "bundles": len(catalog.bundles),
            "managers": managers,
            "fzf": fzf_path or "",
            "root": is_root(),
            "sudo": shutil.which("sudo") or "",
            "paths": paths,
            "verify": {"errors": errors, "warnings": warnings},
            "suggestions": suggestions,
        })
        return 1 if errors else 0

    ui.header("Doctor")
    print(f"  host       {host or 'unsupported'}")
    print(f"  target     {target or 'not selected'}")
    print(f"  python     {sys.version.split()[0]}")
    print(f"  catalog    {catalog.data_dir}")
    print(f"  contents   {len(catalog.tools)} tools, {len(catalog.bundles)} bundles")
    print(f"  fzf        {fzf_path or 'not found (plain picker fallback)'}")
    print(f"  privileges {'root' if is_root() else ('sudo available' if shutil.which('sudo') else 'no sudo')}")
    print()
    ui.header("Package managers")
    rows = [[m["label"], m["binary"], m["path"] or "not found"] for m in managers]
    render_table(ui, ("MANAGER", "BINARY", "PATH"), rows, {0: 14, 1: 12, 2: 56})
    print()
    ui.header("User binary paths")
    rows = [[item["label"], item["path"], "yes" if item["exists"] else "no", "yes" if item["on_path"] else "no"] for item in paths]
    render_table(ui, ("PATH", "DIRECTORY", "EXISTS", "ON PATH"), rows, {0: 24, 1: 52})
    print()
    ui.header("Catalog checks")
    if errors:
        ui.error(f"{len(errors)} error(s)")
        for message in errors[:10]:
            ui.error(message)
    else:
        ui.ok("no catalog errors")
    if warnings:
        ui.warn(f"{len(warnings)} warning(s)")
    print()
    if suggestions:
        ui.header("Suggestions")
        for suggestion in suggestions:
            print(f"  - {suggestion}")
        print()
    return 1 if errors else 0


def cmd_completion(args: argparse.Namespace, ui: UI) -> int:
    shell = args.shell
    if shell == "bash":
        print(r'''# bash completion for omnicli
_omnicli_complete() {
    local cur prev cmd
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    cmd="${COMP_WORDS[1]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    local commands="search list categories info install remove update upgrade installed bundles bundle doctor stats export verify completion"
    local common="--platform --source --color --json -h --help"
    case "$prev" in
        --platform) COMPREPLY=( $(compgen -W "ubuntu kali windows" -- "$cur") ); return 0;;
        --source) COMPREPLY=( $(compgen -W "apt snap pipx go npm cargo gem winget choco scoop manual" -- "$cur") ); return 0;;
        --color) COMPREPLY=( $(compgen -W "auto always never" -- "$cur") ); return 0;;
        --format) COMPREPLY=( $(compgen -W "json tsv csv" -- "$cur") ); return 0;;
    esac
    if [[ $COMP_CWORD -eq 1 ]]; then
        COMPREPLY=( $(compgen -W "$commands $common" -- "$cur") )
        return 0
    fi
    case "$cmd" in
        install|info|remove)
            COMPREPLY=( $(compgen -W "$(omnicli list --ids 2>/dev/null) $common" -- "$cur") );;
        bundle)
            COMPREPLY=( $(compgen -W "$(omnicli bundles --ids 2>/dev/null) $common" -- "$cur") );;
        completion)
            COMPREPLY=( $(compgen -W "bash zsh fish" -- "$cur") );;
        export)
            COMPREPLY=( $(compgen -W "--format --output $common" -- "$cur") );;
        *)
            COMPREPLY=( $(compgen -W "$common" -- "$cur") );;
    esac
}
complete -F _omnicli_complete omnicli
''')
    elif shell == "zsh":
        print(r'''#compdef omnicli
_omnicli() {
  local -a commands tools bundles
  commands=(
    'search:search the catalog'
    'list:list catalog tools'
    'categories:list categories'
    'info:show one tool'
    'install:install tools'
    'remove:remove tools'
    'update:refresh package metadata'
    'upgrade:upgrade installed catalog tools'
    'installed:list installed catalog tools'
    'bundles:list bundles'
    'bundle:install a bundle'
    'doctor:check the environment'
    'stats:catalog statistics'
    'export:export the catalog'
    'verify:validate the catalog'
    'completion:print shell completion'
  )
  if (( CURRENT == 2 )); then
    _describe 'command' commands
    return
  fi
  case $words[2] in
    install|info|remove)
      tools=(${(f)"$(omnicli list --ids 2>/dev/null)"})
      _describe 'tool' tools;;
    bundle)
      bundles=(${(f)"$(omnicli bundles --ids 2>/dev/null)"})
      _describe 'bundle' bundles;;
    completion)
      _values 'shell' bash zsh fish;;
    *)
      _arguments \
        '--platform[target platform]:platform:(ubuntu kali windows)' \
        '--source[force a backend]:source:(apt snap pipx go npm cargo gem winget choco scoop manual)' \
        '--color[color mode]:mode:(auto always never)' \
        '--json[machine-readable output]' \
        '*:argument:';;
  esac
}
_omnicli "$@"
''')
    else:
        print(r'''# fish completion for omnicli
complete -c omnicli -f
complete -c omnicli -n '__fish_use_subcommand' -a search -d 'Search the catalog'
complete -c omnicli -n '__fish_use_subcommand' -a list -d 'List catalog tools'
complete -c omnicli -n '__fish_use_subcommand' -a categories -d 'List categories'
complete -c omnicli -n '__fish_use_subcommand' -a info -d 'Show one tool'
complete -c omnicli -n '__fish_use_subcommand' -a install -d 'Install tools'
complete -c omnicli -n '__fish_use_subcommand' -a remove -d 'Remove tools'
complete -c omnicli -n '__fish_use_subcommand' -a update -d 'Refresh package metadata'
complete -c omnicli -n '__fish_use_subcommand' -a upgrade -d 'Upgrade installed catalog tools'
complete -c omnicli -n '__fish_use_subcommand' -a installed -d 'List installed catalog tools'
complete -c omnicli -n '__fish_use_subcommand' -a bundles -d 'List bundles'
complete -c omnicli -n '__fish_use_subcommand' -a bundle -d 'Install a bundle'
complete -c omnicli -n '__fish_use_subcommand' -a doctor -d 'Check the environment'
complete -c omnicli -n '__fish_use_subcommand' -a stats -d 'Catalog statistics'
complete -c omnicli -n '__fish_use_subcommand' -a export -d 'Export the catalog'
complete -c omnicli -n '__fish_use_subcommand' -a verify -d 'Validate the catalog'
complete -c omnicli -n '__fish_use_subcommand' -a completion -d 'Print shell completion'
complete -c omnicli -n '__fish_seen_subcommand_from install info remove' -a '(omnicli list --ids 2>/dev/null)'
complete -c omnicli -n '__fish_seen_subcommand_from bundle' -a '(omnicli bundles --ids 2>/dev/null)'
complete -c omnicli -n '__fish_seen_subcommand_from completion' -a 'bash zsh fish'
complete -c omnicli -l platform -a 'ubuntu kali windows' -d 'Target platform'
complete -c omnicli -l source -a 'apt snap pipx go npm cargo gem winget choco scoop manual' -d 'Force a backend'
complete -c omnicli -l color -a 'auto always never' -d 'Color mode'
complete -c omnicli -l json -d 'Machine-readable output'
''')
    return 0


# ── CLI ──────────────────────────────────────────────────────────────────────

def add_common_options(parser: argparse.ArgumentParser, suppress: bool) -> None:
    def default(value: object) -> object:
        return argparse.SUPPRESS if suppress else value

    parser.add_argument("--platform", choices=PLATFORMS, default=default(None), help="target platform (default: detect the host)")
    parser.add_argument("--source", choices=SOURCE_KINDS, default=default(None), help="force one backend instead of the first available")
    parser.add_argument("--color", choices=("auto", "always", "never"), default=default("auto"), help="color mode (default: auto)")
    parser.add_argument("--json", action="store_true", default=default(False), help="machine-readable output where supported")


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    add_common_options(common, suppress=True)
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="One catalog, three platforms, every package manager: Ubuntu, Kali Linux and Windows.",
        epilog=(
            "examples:\n"
            "  omnicli search subdomain\n"
            "  omnicli info nuclei\n"
            "  omnicli install nmap ffuf nuclei\n"
            "  omnicli bundle recon\n"
            "  omnicli install --platform ubuntu -n surveillance\n"
            "  omnicli install --platform windows -n nmap wireshark\n"
            "  omnicli installed\n"
            "  omnicli upgrade -y\n"
            "  omnicli doctor\n"
            "  omnicli export --format json --output catalog.json\n"
            "  omnicli completion zsh > ~/.zfunc/_omnicli\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add_common_options(parser, suppress=False)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p = sub.add_parser("search", parents=[common], help="search the catalog")
    p.add_argument("terms", nargs="+", metavar="TERM", help="words to match (all must match)")
    p.add_argument("--category", help="restrict to one category")
    p.add_argument("--limit", type=int, default=0, help="maximum results (0 = all)")

    p = sub.add_parser("list", parents=[common], help="list catalog tools")
    p.add_argument("category_pos", nargs="?", metavar="CATEGORY", help="restrict to one category")
    p.add_argument("--category", help="restrict to one category")
    p.add_argument("--tag", help="restrict to tools whose tags contain this word")
    p.add_argument("--ids", action="store_true", help="print ids only (for completion and scripts)")
    p.add_argument("--installed", action="store_true", help="only tools detected as installed")

    sub.add_parser("categories", parents=[common], help="list categories with counts")

    p = sub.add_parser("info", parents=[common], help="show one tool")
    p.add_argument("tool", metavar="TOOL", help="tool id or name")

    p = sub.add_parser("install", parents=[common], help="install tools (no arguments opens the picker)")
    p.add_argument("tools", nargs="*", metavar="TOOL", help="tool ids or names; commas are accepted")
    p.add_argument("-n", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    p.add_argument("--force", action="store_true", help="install even when the tool looks installed")

    p = sub.add_parser("remove", parents=[common], help="remove catalog tools")
    p.add_argument("tools", nargs="*", metavar="TOOL", help="tool ids or names (no arguments opens the picker)")
    p.add_argument("-n", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    p.add_argument("--purge", action="store_true", help="purge apt configuration files too")

    p = sub.add_parser("update", parents=[common], help="refresh package-manager metadata")
    p.add_argument("-n", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("-y", "--yes", action="store_true", help="accepted for symmetry; update does not prompt")

    p = sub.add_parser("upgrade", parents=[common], help="upgrade installed catalog tools")
    p.add_argument("tools", nargs="*", metavar="TOOL", help="tool ids or names (default: all installed)")
    p.add_argument("-n", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")

    p = sub.add_parser("installed", parents=[common], help="list installed catalog tools")
    p.add_argument("--category", help="restrict to one category")

    sub.add_parser("bundles", parents=[common], help="list curated bundles").add_argument("--ids", action="store_true", help="print bundle names only")

    p = sub.add_parser("bundle", parents=[common], help="install a bundle (no name opens the picker)")
    p.add_argument("name", nargs="?", metavar="NAME", help="bundle name")
    p.add_argument("-n", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    p.add_argument("--force", action="store_true", help="install even when tools look installed")

    sub.add_parser("doctor", parents=[common], help="check managers, paths and catalog integrity")
    sub.add_parser("stats", parents=[common], help="catalog statistics")

    p = sub.add_parser("export", parents=[common], help="export the catalog")
    p.add_argument("--format", choices=("json", "tsv", "csv"), default="json", help="output format (default: json)")
    p.add_argument("--output", metavar="PATH", help="write to a file instead of stdout; - means stdout")

    p = sub.add_parser("verify", parents=[common], help="validate the catalog and bundled sources")
    p.add_argument("--apt-index", metavar="INDEX_JSON", help="also check apt names against a package index dump")
    p.add_argument("--strict", action="store_true", help="treat warnings as failures")

    p = sub.add_parser("completion", help="print shell completion")
    p.add_argument("shell", choices=("bash", "zsh", "fish"), help="target shell")

    return parser


def dispatch(args: argparse.Namespace, catalog: Catalog, ui: UI, platform: Optional[str]) -> int:
    command = args.command
    if command == "search":
        return cmd_search(args, catalog, ui, platform)
    if command == "list":
        return cmd_list(args, catalog, ui, platform)
    if command == "categories":
        return cmd_categories(args, catalog, ui)
    if command == "info":
        return cmd_info(args, catalog, ui, platform)
    if command == "install":
        assert platform is not None
        return cmd_install(args, catalog, ui, platform)
    if command == "remove":
        assert platform is not None
        return cmd_remove(args, catalog, ui, platform)
    if command == "update":
        assert platform is not None
        return cmd_update(args, catalog, ui, platform)
    if command == "upgrade":
        assert platform is not None
        return cmd_upgrade(args, catalog, ui, platform)
    if command == "installed":
        assert platform is not None
        return cmd_installed(args, catalog, ui, platform)
    if command == "bundles":
        return cmd_bundles(args, catalog, ui)
    if command == "bundle":
        assert platform is not None
        return cmd_bundle(args, catalog, ui, platform)
    if command == "doctor":
        return cmd_doctor(args, catalog, ui)
    if command == "stats":
        return cmd_stats(args, catalog, ui)
    if command == "export":
        return cmd_export(args, catalog, ui, platform)
    if command == "verify":
        return cmd_verify(args, catalog, ui)
    raise OmniError(f"unknown command {command!r}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    if os.name == "nt":
        try:
            os.system("")
        except OSError:
            pass
    ui = UI(color_enabled(getattr(args, "color", "auto")))
    try:
        if args.command == "completion":
            return cmd_completion(args, ui)
        catalog = load_catalog()
        platform: Optional[str] = None
        if args.command in PLATFORM_COMMANDS:
            platform = require_platform(getattr(args, "platform", None))
            if args.command in MUTATING_COMMANDS:
                guard_platform(args.command, platform, getattr(args, "dry_run", False))
        else:
            platform = getattr(args, "platform", None) or detect_platform()
        return dispatch(args, catalog, ui, platform)
    except OmniError as exc:
        ui.error(str(exc))
        return 2
    except BrokenPipeError:
        return 0
    except KeyboardInterrupt:
        print()
        ui.warn("interrupted")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
