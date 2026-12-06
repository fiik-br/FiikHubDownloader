#!/usr/bin/env bash
# Instalador do FiikHubDownloader para Arch Linux.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

MISSING=()

have_pkg() { pacman -Q "$1" >/dev/null 2>&1; }
have_cmd() { command -v "$1" >/dev/null 2>&1; }

echo "==> Verificando dependências do sistema (Arch Linux)…"

if have_cmd python3; then
    echo "  ✓ python"
else
    MISSING+=("python")
fi

# GTK4/libadwaita e os bindings Python vêm do sistema, não do pip.
if python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1')" >/dev/null 2>&1; then
    echo "  ✓ gtk4 / libadwaita / python-gobject"
else
    MISSING+=("gtk4" "libadwaita" "python-gobject")
fi

if have_cmd ffmpeg; then
    echo "  ✓ ffmpeg"
else
    MISSING+=("ffmpeg")
fi

if python3 -c "import yt_dlp" >/dev/null 2>&1; then
    echo "  ✓ yt-dlp"
elif have_pkg yt-dlp; then
    echo "  ✓ yt-dlp"
else
    MISSING+=("yt-dlp")
fi

if python3 -c "import mutagen" >/dev/null 2>&1; then
    echo "  ✓ python-mutagen"
else
    MISSING+=("python-mutagen")
fi

if [ ${#MISSING[@]} -gt 0 ]; then
    echo ""
    echo "Faltam as seguintes dependências:"
    printf '  - %s\n' "${MISSING[@]}"
    echo ""
    echo "Instale com:"
    echo "  sudo pacman -S ${MISSING[*]}"
    echo ""
    echo "Depois execute novamente: ./install.sh"
    exit 1
fi

# yt-dlp pode vir do sistema ou, em último caso, de um venv local.
if python3 -c "import yt_dlp" >/dev/null 2>&1 && python3 -c "import mutagen" >/dev/null 2>&1; then
    echo "==> Dependências Python já disponíveis no sistema."
else
    echo "==> Criando ambiente virtual Python…"
    if [ ! -d .venv ]; then
        # --system-site-packages para enxergar o PyGObject do sistema
        python3 -m venv --system-site-packages .venv
    fi
    ./.venv/bin/pip install --quiet --upgrade -r requirements.txt
    echo "==> yt-dlp instalado no ambiente virtual."
fi

# Integração de desktop (atalho no menu de aplicativos), sem sudo
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
mkdir -p "$DESKTOP_DIR" "$ICON_DIR"
cp assets/Icon.svg "$ICON_DIR/fiikhubdownloader.svg"
sed -e "s|@PROJECT_DIR@|$PROJECT_DIR|g" fiikhubdownloader.desktop.in \
    > "$DESKTOP_DIR/fiikhubdownloader.desktop"
echo "==> Atalho instalado em $DESKTOP_DIR/fiikhubdownloader.desktop"

echo ""
echo "Instalação concluída. Para executar:"
echo "  $PROJECT_DIR/run.sh"
echo ""
echo "Ou procure por 'FiikHubDownloader' no menu de aplicativos."
