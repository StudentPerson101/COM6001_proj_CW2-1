#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
umask 077
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -I -c 'import pip,sqlite3,sys; sys.exit(sys.version_info[:2] != (3,13) or sys.prefix == sys.base_prefix)' 2>/dev/null; then
    if [[ -e .venv || -L .venv ]]; then
        echo 'The local Python environment is incomplete. Move .venv aside and try again. Keep data unchanged.' >&2
        exit 1
    fi
    if command -v python3.13 >/dev/null && python3.13 -I -c 'import ensurepip, sqlite3, venv' 2>/dev/null; then
        python3.13 -I -m venv .venv
    else
        echo 'MDI needs Python 3.13 with virtual environment support.'
        echo 'Setup can use uv to prepare a private environment here. It may download uv, Python 3.13 and pip.'
        echo 'This leaves your system Python unchanged. No administrator password is needed.'
        read -r -p 'Continue with setup? [y/N] ' answer || answer=n
        case "$answer" in
            y|Y|yes|YES|Yes) ;;
            *) echo 'Setup cancelled. You can install Python 3.13 and python3.13-venv yourself, then run this file again.'; exit 1 ;;
        esac
        if ! command -v python3 >/dev/null; then
            echo 'Install python3 from your software manager and try again.' >&2
            exit 1
        fi
        python3 -I linux_setup.py
    fi
fi
exec .venv/bin/python -B launch.py
