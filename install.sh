#!/bin/sh
# Installs nautilus-notas for the current user (no root needed).
# Instala o nautilus-notas para o usuário atual (não precisa de senha de administrador).
set -eu
cd "$(dirname "$0")"

DADOS="${XDG_DATA_HOME:-$HOME/.local/share}"
EXT="$DADOS/nautilus-python/extensions"
ICONES="$DADOS/icons/hicolor/scalable/emblems"

case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}" in pt*) PT=1 ;; *) PT=0 ;; esac
msg() { if [ "$PT" = 1 ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }

install -D -m 644 notas.py "$EXT/notas.py"
for icone in icons/nota-post-it*.svg; do
    install -D -m 644 "$icone" "$ICONES/$(basename "$icone")"
done

msg "Instalado em $EXT/notas.py" "Installed to $EXT/notas.py"

if ! find /usr/lib /usr/lib64 /usr/local/lib -name 'libnautilus-python.so' 2>/dev/null | grep -q .; then
    msg "Atenção: não encontrei o nautilus-python, que é necessário. Instale-o:" \
        "Warning: nautilus-python, which is required, was not found. Install it:"
    echo "  Debian/Ubuntu: sudo apt install python3-nautilus"
    echo "  Fedora:        sudo dnf install nautilus-python"
    echo "  Arch:          sudo pacman -S python-nautilus"
fi

msg "Para começar a usar, reinicie o gerenciador de arquivos (isso fecha as janelas dele):  nautilus -q" \
    "To start using it, restart Files (this closes its windows):  nautilus -q"
