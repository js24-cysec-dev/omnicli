# omnicli

**One catalog. Three platforms. Every package manager.**

`omnicli` is a dependency-free Python package-manager front end for **Ubuntu**, **Kali Linux** and **Windows**. It ships a curated catalog of **534 cybersecurity tools and everyday applications** and knows how to install each one with `apt`, `snap`, `pipx`, `go`, `npm`, `cargo`, `gem`, `winget`, `choco`, `scoop`, or a manual download.

It does not replace your package manager — it chooses the right one for the target platform, shows the exact commands first, and keeps the catalog in one searchable place.

```
$ omnicli search subdomain
▸ Search · 6 result(s)
ID            NAME          CATEGORY  SUMMARY
amass         Amass         recon     Attack-surface mapping and subdomain enumeration
assetfinder   Assetfinder   recon     Find domains and subdomains related to a target
...
```

---

## Highlights

- **534 tools** in 27 categories, with per-platform sources for Ubuntu, Kali and Windows.
- **28 bundles** for common workflows: recon, web, AD, forensics, desktop, dev, media, gaming and more.
- **Dry-run by default friendly** — `-n` prints every command without touching the machine.
- **Explicit plans** — every install, remove and upgrade shows the source, package and status before it runs.
- **Host safety** — a macOS or other non-target host can simulate, but cannot accidentally run Linux or Windows installers.
- **Interactive picker** — uses `fzf` when available, with a plain numbered fallback.
- **Machine-readable output** — `--json`, plus `export` to JSON, TSV and CSV.
- **Health checks** — `doctor` inspects managers and paths; `verify` validates the catalog and bundle references.
- **Shell completion** — bash, zsh and fish; a PowerShell helper is created by the Windows installer.
- **No telemetry, no background daemon, no third-party Python packages.**

---

## Requirements

| Component | Requirement |
|---|---|
| Python | 3.9 or newer |
| Ubuntu / Kali | `apt` (and optionally `snap`, `pipx`, `go`, `npm`, `cargo`, `gem`) |
| Windows | `winget` recommended; `choco`, `scoop`, `go`, `pipx` supported |
| Picker | optional `fzf` |
| Privileges | `sudo` for system installs on Linux; an elevated shell for some Windows installers |

Run `omnicli doctor` after installation to see exactly what is available.

---

## Install

### Ubuntu and Kali Linux

From this directory:

```bash
./install.sh
```

The default user install writes:

```
~/.local/bin/omnicli
~/.local/share/omnicli/catalog.psv
~/.local/share/omnicli/bundles.psv
```

If `~/.local/bin` is not on your `PATH`, the installer prints the line to add.

System-wide install:

```bash
sudo ./install.sh --system
```

Custom prefix:

```bash
./install.sh --prefix "$HOME/.opt/omnicli"
```

Remove it again:

```bash
./install.sh --uninstall
# or, for a system install:
sudo ./install.sh --system --uninstall
```

### Windows

In PowerShell, from this directory:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The installer copies the program and catalog to `%LOCALAPPDATA%\omnicli`, creates `omnicli.cmd`, and adds that directory to the **user** `PATH`. Open a new terminal afterwards.

Custom directory:

```powershell
.\install.ps1 -Prefix C:\Tools\omnicli
```

Remove it:

```powershell
.\install.ps1 -Uninstall
```

If Python is not on `PATH`, install it from [python.org](https://www.python.org/downloads/windows/) and enable **Add python.exe to PATH**, or set `OMNICLI_PYTHON` to the full path of `python.exe`.

---

## Quick start

```bash
# Search everything, then inspect one entry
omnicli search subdomain
omnicli info nuclei

# Install on the detected host
omnicli install nmap ffuf nuclei

# Preview a Linux install without running commands
omnicli install --platform ubuntu -n nmap ffuf

# Install a curated workflow
omnicli bundle starter --platform kali -n

# See what the catalog detects locally
omnicli installed

# Upgrade installed catalog tools
omnicli upgrade -y

# Check managers, paths and catalog integrity
omnicli doctor
```

Bare `omnicli install` opens the interactive picker. Bare `omnicli remove` picks from tools detected on the machine. Bare `omnicli bundle` picks from the bundle list.

---

## Commands

| Command | What it does |
|---|---|
| `search TERM...` | Search ids, names, categories, summaries, commands, tags and notes. |
| `list [CATEGORY]` | List the catalog; supports `--tag`, `--ids`, `--installed`, `--json`. |
| `categories` | Show categories, groups and tool counts. |
| `info TOOL` | Show sources for every platform, notes, homepage and local installation state. |
| `install [TOOL...]` | Plan and install tools; no arguments opens the picker. |
| `remove [TOOL...]` | Remove tools through the manager that installed them. |
| `update` | Refresh package-manager metadata only (`apt-get update`, winget/scoop sources). |
| `upgrade [TOOL...]` | Upgrade installed catalog tools (default: all detected). |
| `installed` | List locally detected catalog tools and their source. |
| `bundles` | List curated bundles; `--ids` for scripts. |
| `bundle [NAME]` | Install a bundle; no name opens the picker. |
| `doctor` | Check Python, managers, user binary paths, `fzf`, privileges and catalog integrity. |
| `stats` | Catalog totals and per-platform source breakdown. |
| `export` | Export the catalog as JSON, TSV or CSV. |
| `verify` | Validate ids, sources, URLs, bundle references and optional apt indexes. |
| `completion SHELL` | Print bash, zsh or fish completion. |

### Common options

```text
--platform ubuntu|kali|windows   target platform (default: detect the host)
--source KIND                    force apt, snap, pipx, go, npm, cargo, gem,
                                 winget, choco, scoop or manual
--color auto|always|never        colour policy
--json                           machine-readable output where supported
-h, --help                       help for any command
```

Options may appear before or after the subcommand:

```bash
omnicli --platform ubuntu install nmap -n
omnicli install nmap --platform ubuntu -n
```

### Install options

```text
-n, --dry-run   print the plan and commands; change nothing
-y, --yes       skip the confirmation prompt
    --force     install even when the tool appears to be installed
    --purge     remove apt configuration files too (remove only)
```

---

## How source selection works

Each tool has an ordered list of sources **per platform**. `omnicli` walks the list and chooses the first manager that exists on the machine:

```
apt → snap → pipx → go → npm → cargo → gem
winget → choco → scoop → go → pipx
manual (last resort)
```

Examples:

| Tool | Ubuntu source | Kali source | Windows source |
|---|---|---|---|
| `nmap` | `apt:nmap` | `apt:nmap` | `winget:Insecure.Nmap` |
| `nuclei` | `go:…/nuclei/v3@latest` | `apt:nuclei` | `go:…/nuclei/v3@latest` |
| `httpx` | `go:…/httpx@latest` | `apt:httpx-toolkit` | `go:…/httpx@latest` |
| `firefox` | `snap:firefox` | `apt:firefox-esr` | `winget:Mozilla.Firefox` |
| `metasploit` | manual installer | `apt:metasploit-framework` | manual/WSL |

Use `--source` to force one backend:

```bash
omnicli install nmap --platform ubuntu --source apt -n
omnicli install nmap --platform windows --source choco -n
```

If a tool is only available as a manual download, the plan prints the official URL and the tool's notes. The exit code is `2` so scripts can distinguish "manual action remains" from success.

### Installed detection

`omnicli` checks package databases (`dpkg`, `snap`, `pipx`, `npm`, `cargo`, `gem`, `winget`, `choco`, `scoop`) and also looks for the tool's command on `PATH` plus common user bin directories (`~/.local/bin`, `~/go/bin`, `~/.cargo/bin`, Ruby gem bin paths). Install skips tools that already look installed unless `--force` is used.

### Dry runs and remote targets

`-n` never runs a package manager. If the requested platform is not the host, `omnicli` explicitly simulates that platform: it resolves the first automated backend from the catalog and prints the commands even when that manager is not installed locally.

Without `-n`, mutating commands (`install`, `remove`, `update`, `upgrade`, `bundle`) refuse to run when the target platform does not match the host. This is intentional: a macOS host can inspect and simulate Linux/Windows plans, but cannot execute them.

---

## Catalog

**534 tools**, **28 bundles**, **27 categories**.

### Security

| Category | Tools | Focus |
|---|---:|---|
| `recon` | 36 | Subdomains, DNS, scanning, crawling, OSINT identities |
| `web` | 24 | Proxies, fuzzing, SQLi, CMS, TLS |
| `network` | 36 | Capture, MITM, tunnels, pivoting, bandwidth, IDS |
| `wireless` | 16 | Wi-Fi, Bluetooth and radio |
| `exploitation` | 13 | Frameworks, C2, adversary emulation, exploit dev |
| `credentials` | 17 | Cracking, spraying, hashes and wordlists |
| `ad` | 23 | Active Directory collection, coercion and abuse |
| `reversing` | 30 | Disassembly, debugging, mobile and malware analysis |
| `forensics` | 26 | Memory, disk, timelines, event logs and triage |
| `defense` | 21 | Hardening, IDS/IPS, integrity and anti-malware |
| `privacy` | 20 | Vaults, encryption, VPNs and anonymous browsing |
| `cloudsec` | 23 | Containers, supply chain, Kubernetes and cloud posture |
| `mobile` | 9 | Android and iOS analysis and device control |
| `hardware` | 18 | SDR, RFID, NFC, JTAG, firmware and embedded |
| `phishing` | 6 | Authorized awareness and simulation |
| `metapackage` | 27 | Kali Linux metapackages |

### Everyday applications

| Category | Tools | Focus |
|---|---:|---|
| `browser` | 7 | Chrome, Chromium, Firefox, Brave, Edge, Vivaldi, Opera |
| `communication` | 11 | Chat, mail, meetings and calls |
| `development` | 46 | Editors, IDEs, languages, build tools, API clients |
| `terminal` | 19 | Shells, terminals, prompts and CLI upgrades |
| `container` | 16 | Docker, Podman, registries and Kubernetes |
| `database` | 13 | Engines and SQL clients |
| `media` | 19 | Video, photo, audio and home theatre |
| `office` | 15 | Documents, notes, research and study |
| `utility` | 24 | Everyday desktop utilities |
| `virtualization` | 8 | VMs, images and local labs |
| `gaming` | 11 | Steam, Wine, Proton and performance overlays |

### Bundles

| Bundle | Tools | Summary |
|---|---:|---|
| `ad` | 13 | Active Directory collection and abuse from an authorized host |
| `cloud` | 16 | Containers, supply chain, Kubernetes and cloud posture |
| `communication` | 11 | Chat, mail, meetings and calls |
| `container` | 14 | Container engines, desktop UIs, registries and Kubernetes tooling |
| `credentials` | 11 | Cracking, spraying and wordlists |
| `database` | 11 | Database engines and SQL clients |
| `defense` | 13 | Auditing, anti-malware, integrity, IDS and network defense |
| `desktop` | 13 | Everyday desktop essentials |
| `dev` | 30 | Editors, IDEs, compilers, runtimes and API tooling |
| `exploitation` | 9 | Frameworks, shell handling, adversary emulation and exploit dev |
| `forensics` | 13 | Memory, disk, carving, metadata, timelines and logs |
| `gaming` | 11 | Steam, Wine, Proton and performance overlays |
| `hardware` | 17 | SDR, RFID, NFC, JTAG, firmware and embedded development |
| `kali-everything` | 1 | The full Kali metapackage (very large) |
| `media` | 16 | Video, photo, audio and home theatre |
| `mobile` | 10 | Android and iOS app analysis and device control |
| `network` | 16 | Capture, MITM, tunnels, IDS, pivoting and bandwidth checks |
| `office` | 13 | Documents, notes, research and study |
| `phishing` | 6 | Authorized awareness and social-engineering simulations |
| `privacy` | 12 | Vaults, encryption, VPN and anonymous browsing |
| `recon` | 14 | Subdomains, DNS, probing, crawling and OSINT identities |
| `reversing` | 14 | Static and dynamic analysis for binaries, APKs and malware |
| `starter` | 13 | First-pass recon, web, capture, cracking, reversing and a vault |
| `terminal` | 17 | Shells, terminals, prompts and command-line upgrades |
| `virtualization` | 8 | Virtual machines, images and local labs |
| `web` | 11 | Proxies, content discovery, parameter and CMS testing |
| `windows-toolkit` | 16 | Windows triage, debugging, productivity and remote access |
| `wireless` | 11 | Wi-Fi and Bluetooth auditing with external adapters |

### Source coverage

| Platform | Automated | Manual only | Unavailable |
|---|---:|---:|---:|
| Ubuntu | 380 | 119 | 35 |
| Kali | 423 | 103 | 8 |
| Windows | 310 | 169 | 55 |

"Automated" means at least one package-manager source. "Manual only" means the catalog provides an official URL and notes. "Unavailable" is usually a platform-specific tool (for example a Kali metapackage on Ubuntu, or a Linux-only CLI on Windows) where the correct answer is WSL or a native alternative.

---

## Catalog format

`catalog.psv` is a UTF-8, pipe-separated file with 11 fields:

```text
id|name|category|summary|command|ubuntu|kali|windows|homepage|notes|tags
nmap|Nmap|recon|Network mapping, port scanning and NSE scripting|nmap|apt:nmap|apt:nmap|winget:Insecure.Nmap|https://nmap.org|SYN scans need root...|ports,scan
```

Source grammar:

| Kind | Grammar | Installed with |
|---|---|---|
| apt | `apt:package` | `sudo apt-get install -y package` |
| snap | `snap:name[:classic]` | `sudo snap install name [--classic]` |
| pipx | `pipx:package` | `pipx install package` |
| go | `go:module@version` | `go install module@version` |
| npm | `npm:package` | `npm install -g package` |
| cargo | `cargo:package` | `cargo install package` |
| gem | `gem:package` | `gem install --user-install package` |
| winget | `winget:ID` | `winget install --id ID -e` |
| choco | `choco:package` | `choco install -y package` |
| scoop | `scoop:package` | `scoop install package` |
| manual | `manual:https://…` | prints the official URL |

Semicolons separate alternates. A dash (`-`) means the tool is unavailable on that platform.

`bundles.psv` is a three-field file:

```text
name|summary|tool-id tool-id tool-id
```

---

## Updating, upgrading and refreshing

| Action | Command | Behaviour |
|---|---|---|
| Refresh indexes | `omnicli update` | Runs `apt-get update`, `winget source update`, `scoop update`; never upgrades packages. |
| Upgrade installed catalog tools | `omnicli upgrade` | Detects sources, then uses `apt-get install --only-upgrade`, `snap refresh`, `pipx upgrade`, `go install @latest`, `npm update -g`, `cargo install --force`, `gem update`, `winget upgrade`, `choco upgrade` or `scoop update`. |
| Upgrade one tool | `omnicli upgrade nuclei` | Same, limited to the named tool. |
| Preview | `omnicli upgrade -n` | Prints the plan and commands. |

`update` does not imply `upgrade`. This mirrors the distinction between refreshing package indexes and changing installed software.

---

## Data locations

`omnicli` looks for `catalog.psv` in this order:

1. `$OMNICLI_DATA`
2. The script directory (portable install)
3. `$SCRIPT_DIR/data`
4. `$SCRIPT_DIR/../share/omnicli` (prefix installs)
5. `$XDG_DATA_HOME/omnicli`
6. `~/.local/share/omnicli`
7. `%LOCALAPPDATA%\omnicli`
8. `/usr/local/share/omnicli`
9. `/usr/share/omnicli`

`bundles.psv` is loaded from the same directory. To use a separate catalog checkout without reinstalling:

```bash
OMNICLI_DATA=/path/to/catalog omnicli stats
```

---

## Safety and scope

- The catalog is for **authorized security testing, lab work and defensive operations**. Tools such as Metasploit, Caldera, Coercer, Responder and the phishing simulators must only be used against systems you own or have explicit permission to test.
- `omnicli` runs standard package managers. Their own prompts, signatures, repositories and licenses still apply.
- System package installs use `sudo` on Linux. User-level managers (`pipx`, `go`, `cargo`, `npm`, `gem --user-install`) do not.
- Manual entries deliberately stop and show the official URL rather than piping remote scripts into a shell.
- No analytics, telemetry or automatic background updates.
- Windows entries for Linux-only tools point at WSL or a native alternative instead of pretending an apt package exists.

### Exit codes

| Code | Meaning |
|---:|---|
| `0` | Success (or a completed dry run) |
| `1` | An execution or verification failure |
| `2` | Manual action remains (URL printed) or a user-facing usage error |
| `3` | Tool or package manager unavailable for the selected platform |
| `130` | Interrupted |

---

## Development

The project is intentionally small:

```text
omnicli/
├── omnicli.py              # the CLI (standard library only)
├── catalog.psv             # generated catalog
├── bundles.psv             # generated bundles
├── install.sh              # Ubuntu/Kali installer
├── install.ps1             # Windows installer
├── completion/             # generated bash, zsh and fish completion
├── tools/build_catalog.py  # catalog source of truth
└── tests/test_omnicli.py   # unit and CLI tests
```

Run the checks:

```bash
python3 -m py_compile omnicli.py
python3 -m unittest discover -s tests -v
python3 omnicli.py verify
bash -n install.sh
```

Rebuild the catalog after editing `tools/build_catalog.py`:

```bash
python3 tools/build_catalog.py
```

Verify apt package names against a downloaded Ubuntu/Kali package index:

```bash
python3 tools/build_catalog.py --check-apt /path/to/index.json
```

The development index used for this revision contains Ubuntu 24.04 noble (`main`, `universe`, `multiverse`, `restricted`) and Kali rolling (`main`, `contrib`, `non-free`, `non-free-firmware`). Re-run the check when targeting a different release.

Regenerate completion files:

```bash
python3 omnicli.py completion bash > completion/omnicli.bash
python3 omnicli.py completion zsh  > completion/_omnicli
python3 omnicli.py completion fish > completion/omnicli.fish
```

### Adding a tool

1. Add a `T(...)` row to `tools/build_catalog.py` in the relevant section.
2. Give each platform either a source or `-`.
3. Rebuild the catalog.
4. Run `omnicli verify` and the apt check if the tool uses apt.
5. Add it to a bundle if it belongs to a common workflow.

---

## Troubleshooting

**`omnicli: command not found`**  
Add the installer's bin directory to `PATH`. For the default Linux install: `export PATH="$HOME/.local/bin:$PATH"`.

**`No package manager found` / `doctor` shows missing backends**  
Install the relevant manager. `doctor` prints a hint for every backend, for example `sudo apt-get install -y pipx && pipx ensurepath` or <https://chocolatey.org/install>.

**`confirmation needed but stdin is not a terminal`**  
Use `-y`, or run the command interactively.

**`this host is not Ubuntu, Kali or Windows`**  
That is the safety guard. Use `-n` to simulate, or run `omnicli` on the target machine.

**A package name changed in a newer distro release**  
The catalog pins package names, not versions. Run `omnicli verify --apt-index <index.json>` with a current index, or use `--source manual` / a different backend. `omnicli info TOOL` shows every available source.

**Windows: Python opens the Microsoft Store**  
That is the Store alias, not a real interpreter. Install Python from python.org and re-run `install.ps1`, or set `OMNICLI_PYTHON` to the full path of `python.exe`.

**Windows: a Linux-only tool is marked manual/unavailable**  
Use WSL (`wsl --install`) and run the Linux installer inside the distribution. The catalog intentionally does not pretend those tools have native Windows packages.

---

## Design notes

- **One file, standard library only.** `omnicli.py` runs anywhere Python 3.9+ is available; the catalog is plain data.
- **The catalog is the interface.** Every tool is discoverable through `search`, `list`, `info`, `export` and shell completion.
- **Prefer verified native sources.** Ubuntu and Kali apt names were checked against real package indexes; Kali-only names are not offered on Ubuntu. Where a native package is missing, the catalog uses `go install`, `pipx`, `snap`, `cargo`, `gem`, or a manual URL instead of a fake package.
- **No hidden execution.** `-n` prints exactly what would run. Real runs show the same commands and ask once.
- **Bundles are just tool lists.** They compose existing entries, so they inherit the same per-platform resolution and safety checks.

---

*Ubuntu, Kali Linux and Windows are the supported targets. macOS is not a target platform; it can run the CLI for catalog browsing and dry-run simulation.*
