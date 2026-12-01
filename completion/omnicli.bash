# bash completion for omnicli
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

