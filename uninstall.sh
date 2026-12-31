#!/bin/sh
# Removes nautilus-notas. The notes themselves stay stored on your files and folders.
# Remove o nautilus-notas. As notas em si continuam guardadas nos seus arquivos e pastas.
set -eu

DADOS="${XDG_DATA_HOME:-$HOME/.local/share}"
case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}" in pt*) PT=1 ;; *) PT=0 ;; esac
msg() { if [ "$PT" = 1 ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }

rm -f "$DADOS/nautilus-python/extensions/notas.py"
for cor in "" -azul -laranja -rosa -roxo -verde; do
    rm -f "$DADOS/icons/hicolor/scalable/emblems/nota-post-it$cor.svg"
done

msg "Removido. As notas continuam guardadas nos arquivos e voltam a aparecer se você reinstalar." \
    "Removed. Your notes stay stored on the files and show up again if you reinstall."
msg "Reinicie o gerenciador de arquivos (isso fecha as janelas dele):  nautilus -q" \
    "Restart Files (this closes its windows):  nautilus -q"
