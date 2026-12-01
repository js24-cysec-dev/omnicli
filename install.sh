#!/usr/bin/env bash
# omnicli installer for Ubuntu, Kali Linux and other Unix-like hosts.
#
#   ./install.sh                 install for the current user (~/.local)
#   sudo ./install.sh --system   install system-wide (/usr/local)
#   ./install.sh --uninstall     remove the current user's installation
#
# The catalog is plain data; no network access is required to install.

set -euo pipefail

PROG="omnicli"
VERSION="1.0.0"
SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

PREFIX="${PREFIX:-$HOME/.local}"
BINDIR=""
DATADIR=""
SYSTEM=0
UNINSTALL=0
COMPLETION=1
PREFIX_SET=0

if [[ -t 1 ]]; then
    C_LAV=$'\033[38;2;208;188;255m'
    C_MINT=$'\033[38;2;181;232;201m'
    C_BUTTER=$'\033[38;2;246;227;161m'
    C_ROSE=$'\033[38;2;242;184;181m'
    C_DIM=$'\033[2m'
    C_OFF=$'\033[0m'
else
    C_LAV="" C_MINT="" C_BUTTER="" C_ROSE="" C_DIM="" C_OFF=""
fi

say() { printf '%s\n' "$*"; }
ok() { printf '%s✔%s %s\n' "$C_MINT" "$C_OFF" "$*"; }
note() { printf '%s%s%s\n' "$C_DIM" "$*" "$C_OFF"; }
warn() { printf '%s▲%s %s\n' "$C_BUTTER" "$C_OFF" "$*" >&2; }
die() { printf '%s✖%s %s\n' "$C_ROSE" "$C_OFF" "$*" >&2; exit 1; }

usage() {
    cat <<EOF
${PROG} installer ${VERSION}

Usage: ./install.sh [options]

Options:
  --prefix DIR       install prefix (default: ~/.local)
  --bindir DIR       directory for the launcher (default: PREFIX/bin)
  --datadir DIR      directory for catalog.psv (default: PREFIX/share/omnicli)
  --system           install under /usr/local; requires root
  --no-completion    skip bash/zsh/fish completion files
  --uninstall        remove the installed launcher, catalog and completions
  -h, --help         show this help

Examples:
  ./install.sh
  sudo ./install.sh --system
  ./install.sh --prefix "\$HOME/.opt/omnicli"
  ./install.sh --uninstall
EOF
}

expand_tilde() {
    case "$1" in
        "~") printf '%s' "$HOME" ;;
        "~/"*) printf '%s/%s' "$HOME" "${1#\~/}" ;;
        *) printf '%s' "$1" ;;
    esac
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --prefix)
            [[ $# -ge 2 ]] || die "--prefix needs a directory"
            PREFIX="$(expand_tilde "$2")"
            PREFIX_SET=1
            shift 2
            ;;
        --prefix=*)
            PREFIX="$(expand_tilde "${1#--prefix=}")"
            PREFIX_SET=1
            shift
            ;;
        --bindir)
            [[ $# -ge 2 ]] || die "--bindir needs a directory"
            BINDIR="$(expand_tilde "$2")"
            shift 2
            ;;
        --bindir=*)
            BINDIR="$(expand_tilde "${1#--bindir=}")"
            shift
            ;;
        --datadir)
            [[ $# -ge 2 ]] || die "--datadir needs a directory"
            DATADIR="$(expand_tilde "$2")"
            shift 2
            ;;
        --datadir=*)
            DATADIR="$(expand_tilde "${1#--datadir=}")"
            shift
            ;;
        --system)
            SYSTEM=1
            shift
            ;;
        --no-completion)
            COMPLETION=0
            shift
            ;;
        --uninstall)
            UNINSTALL=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            die "unknown option: $1 (try --help)"
            ;;
    esac
done

if [[ $SYSTEM -eq 1 ]]; then
    if [[ $PREFIX_SET -eq 0 ]]; then
        PREFIX="/usr/local"
    fi
    if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
        die "--system needs root; run: sudo ./install.sh --system"
    fi
fi

BINDIR="${BINDIR:-$PREFIX/bin}"
DATADIR="${DATADIR:-$PREFIX/share/omnicli}"
BIN_PATH="$BINDIR/$PROG"

bash_completion="${BASH_COMPLETION_DIR:-$PREFIX/share/bash-completion/completions}/$PROG"
zsh_completion="${ZSH_COMPLETION_DIR:-$PREFIX/share/zsh/site-functions}/_$PROG"
fish_completion="${FISH_COMPLETION_DIR:-$PREFIX/share/fish/vendor_completions.d}/$PROG.fish"

if [[ $UNINSTALL -eq 1 ]]; then
    case "$DATADIR" in
        */omnicli) ;;
        *) die "refusing to remove $DATADIR: it does not look like an omnicli data directory" ;;
    esac
    if [[ ! -e "$BIN_PATH" && ! -d "$DATADIR" ]]; then
        warn "nothing installed at $BIN_PATH or $DATADIR"
    fi
    rm -f -- "$BIN_PATH" "$bash_completion" "$zsh_completion" "$fish_completion"
    if [[ -d "$DATADIR" ]]; then
        rm -rf -- "$DATADIR"
    fi
    ok "removed $PROG from $BINDIR and $DATADIR"
    note "open a new shell to refresh completion caches"
    exit 0
fi

[[ -f "$SOURCE_DIR/omnicli.py" ]] || die "omnicli.py not found next to install.sh"
[[ -f "$SOURCE_DIR/catalog.psv" ]] || die "catalog.psv not found next to install.sh"
[[ -f "$SOURCE_DIR/bundles.psv" ]] || die "bundles.psv not found next to install.sh"

command -v python3 >/dev/null 2>&1 || die "python3 is required (Ubuntu/Kali: sudo apt-get install -y python3)"

PY_VERSION="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
PY_MAJOR="${PY_VERSION%%.*}"
PY_MINOR="${PY_VERSION#*.}"
if [[ "$PY_MAJOR" -lt 3 || ( "$PY_MAJOR" -eq 3 && "$PY_MINOR" -lt 9 ) ]]; then
    die "python 3.9 or newer is required; found $PY_VERSION"
fi

mkdir -p -- "$BINDIR" "$DATADIR" || die "cannot create $BINDIR or $DATADIR"

install -m 0755 "$SOURCE_DIR/omnicli.py" "$BIN_PATH"
install -m 0644 "$SOURCE_DIR/catalog.psv" "$DATADIR/catalog.psv"
install -m 0644 "$SOURCE_DIR/bundles.psv" "$DATADIR/bundles.psv"

if [[ $COMPLETION -eq 1 ]]; then
    if mkdir -p -- "$(dirname -- "$bash_completion")" 2>/dev/null; then
        OMNICLI_DATA="$DATADIR" "$BIN_PATH" completion bash > "$bash_completion" 2>/dev/null || \
            warn "could not write bash completion"
    fi
    if mkdir -p -- "$(dirname -- "$zsh_completion")" 2>/dev/null; then
        OMNICLI_DATA="$DATADIR" "$BIN_PATH" completion zsh > "$zsh_completion" 2>/dev/null || \
            warn "could not write zsh completion"
    fi
    if mkdir -p -- "$(dirname -- "$fish_completion")" 2>/dev/null; then
        OMNICLI_DATA="$DATADIR" "$BIN_PATH" completion fish > "$fish_completion" 2>/dev/null || \
            warn "could not write fish completion"
    fi
fi

OMNICLI_DATA="$DATADIR" "$BIN_PATH" --version >/dev/null
if ! OMNICLI_DATA="$DATADIR" "$BIN_PATH" verify >/dev/null; then
    die "installed files failed catalog verification"
fi

ok "installed $PROG $VERSION"
say "  launcher   $BIN_PATH"
say "  catalog    $DATADIR"
say "  python     $PY_VERSION"

case ":$PATH:" in
    *":$BINDIR:"*)
        ;;
    *)
        warn "$BINDIR is not on PATH"
        note "add this to your shell profile:"
        note "  export PATH=\"$BINDIR:\$PATH\""
        ;;
esac

if command -v fzf >/dev/null 2>&1; then
    note "fzf detected: bare 'omnicli install' opens the interactive picker"
else
    note "tip: install fzf for the interactive picker; a plain picker is used otherwise"
fi

cat <<EOF

${C_LAV}${PROG}${C_OFF} is ready. Try:

  ${C_LAV}${PROG}${C_OFF} search subdomain
  ${C_LAV}${PROG}${C_OFF} info nuclei
  ${C_LAV}${PROG}${C_OFF} install nmap ffuf nuclei
  ${C_LAV}${PROG}${C_OFF} bundle starter --platform ubuntu -n
  ${C_LAV}${PROG}${C_OFF} doctor

EOF
