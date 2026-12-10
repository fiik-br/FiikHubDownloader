# FiikHubDownloader

[![English](https://img.shields.io/badge/README-English-blue?logo=googletranslate&logoColor=white)](README.en.md)

Aplicativo desktop Linux para baixar o áudio — ou o vídeo — de conteúdos do
YouTube, convertendo para MP3, M4A, FLAC, OGG, WAV ou MP4. Interface em
GTK4 + libadwaita, download com `yt-dlp` e conversão com `ffmpeg`.

## Sistemas suportados

| Plataforma | Status | Como rodar |
|---|---|---|
| **Linux** (GTK4 ≥ 4.0 + libadwaita) — Arch, Debian/Ubuntu 24.04+, Fedora 39+ | Completo, testado | `./install.sh` |
| **Windows 10/11** — via MSYS2 (UCRT64) | Experimental, funcional | `install.ps1` + `run.bat` |
| **Android** (Android 7+) — APK nativo separado | Experimental | pasta `android/`, ver seção abaixo |

Linux foi feito com **Arch Linux**; qualquer distribuição com GTK4 ≥ 4.0 e
libadwaita funciona:

| Distro | Pacotes necessários |
|---|---|
| Arch / CachyOS / Manjaro | `python python-gobject gtk4 libadwaita ffmpeg yt-dlp python-mutagen` |
| Debian / Ubuntu (24.04+) | `python3 python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg yt-dlp` |
| Fedora 39+ | `python3 python3-gobject gtk4 libadwaita ffmpeg yt-dlp` |

## Download

```bash
git clone https://github.com/fiik-br/FiikHubDownloader.git
cd FiikHubDownloader
```

## Windows (experimental)

No Windows o app roda dentro do **MSYS2** (ambiente UCRT64), que fornece
GTK4, libadwaita e FFmpeg como pacotes prontos. Requisito: Windows 10/11 com
`winget` (ou MSYS2 instalado manualmente de <https://www.msys2.org/>).

```powershell
git clone https://github.com/fiik-br/FiikHubDownloader.git
cd FiikHubDownloader
.\install.ps1   # instala o MSYS2 se preciso, instala dependências e cria atalho
.\run.bat       # executa
```

O `install.ps1` instala o MSYS2 via winget caso não exista, instala os
pacotes `mingw-w64-ucrt-x86_64-*` necessários, verifica se o ambiente
funciona e cria um atalho na área de trabalho. As notificações usam o
toast nativo do Windows 10/11.

## Android (APK nativo, experimental)

Em `android/` existe um **APK nativo** separado, feito com KivyMD + yt-dlp —
o mesmo motor de download do app de desktop. Não compartilha código GTK com
a versão desktop, mas baixa da mesma forma.

**Instalar no celular:** copie `android/bin/fiikhubdownloader-*-debug.apk`
para o aparelho, ative "instalar apps de fontes desconhecidas" e abra. Os
arquivos baixados ficam em `Android/data/com.fiikbr.fiikhubdownloader/files/Download`
(visível pelo gerenciador de arquivos).

**O que funciona:** fila de downloads, progresso, playlist inteira, áudio em
M4A ou OPUS, vídeo MP4 de até 720p.
**O que não funciona (ainda):** conversão de formato (sem FFmpeg no aparelho —
nada de MP3/FLAC/WAV), seletor de pasta fora do diretório do app, cookies do
navegador, seleção individual de itens da playlist.

**Compilar você mesmo** (requer JDK 17+, Android SDK/NDK e `pip install buildozer`):

```bash
cd android
buildozer android debug   # gera android/bin/fiikhubdownloader-*-debug.apk
```

## Instalação (Arch Linux)

```bash
./install.sh   # verifica dependências, cria venv se preciso e instala o atalho
./run.sh       # executa
```

O `install.sh` também instala um atalho em `~/.local/share/applications`
(ícone incluso) — o app aparece no menu como **FiikHubDownloader**.

Em outras distros, instale os pacotes da tabela acima com o gerenciador da sua
distribuição e execute `python3 app.py` na pasta do projeto (o `run.sh` também
funciona em qualquer distro com `yt-dlp` disponível).

### Manual (Arch)

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita ffmpeg yt-dlp python-mutagen
python app.py
```

## Uso

1. Cole a URL do vídeo ou playlist (aceita `youtube.com`, `m.youtube.com`, `music.youtube.com`, `youtu.be`, `youtube-nocookie.com`).
2. Ajuste **qualidade** e **formato**; se precisar de cookies, abra o botão **⚙** no topo e escolha entre navegador ou arquivo `cookies.txt`.
3. Se for uma playlist, ative **Baixar playlist inteira** — ao adicionar, um diálogo permite marcar quais vídeos baixar.
4. Clique em **Adicionar à fila** (pode adicionar vários; eles são baixados em sequência).
5. Clique em **Escolher pasta** para selecionar o destino (padrão: `~/Downloads`).
6. Acompanhe o progresso e o caminho do arquivo salvo no final.

> Com o modo playlist desligado, uma URL de playlist baixa apenas o primeiro vídeo.

## Funcionalidades

- **Qualidade do áudio**: 128, 192, 256 ou 320 kbps.
- **Vídeo em MP4**: baixe o vídeo completo no mesmo lugar da qualidade de áudio — o seletor vira **Resolução** (360p, 480p, 720p, 1080p). O app pega a melhor cópia disponível até a resolução escolhida e remuxa para `.mp4`, com capa embutida.
- **Formato de saída**: MP3, M4A, FLAC, OGG, WAV ou MP4. A capa é embutida em todos exceto WAV (FLAC/OGG usam `python-mutagen`). WAV é PCM sem compressão — a opção de qualidade não se aplica a ele.
- **Playlists**: ative *"Baixar playlist inteira"*; um diálogo lista os vídeos para **marcar quais baixar**. Vídeos indisponíveis são pulados automaticamente, com aviso ao final.
- **Fila de downloads**: adicione quantas URLs quiser — a lista mostra os pendentes (com botão para remover) e os downloads ocorrem em sequência. As configurações são capturadas no momento em que cada item entra na fila. *Cancelar* interrompe o download atual e limpa a fila.
- **Cookies**: para vídeos com bloqueio de idade/login, abra o botão **⚙ Configurações** (no topo) e escolha entre extrair cookies automaticamente do navegador (Firefox, Chrome, etc.) ou usar um arquivo `cookies.txt` exportado — apenas a opção ativa é aplicada.
- **Idiomas**: a interface já vem em inglês por padrão; troque em **⚙ Configurações → Idioma** para português (Brasil) ou espanhol. A escolha fica salva em `~/.config/FiikHubDownloader/config.json`.
- **Notificação desktop** ao concluir cada download (via `notify-send`).
- Escolher a pasta de destino com o seletor nativo de diretório.
- Barra de progresso, nome do vídeo e status em tempo real (obtendo informações → baixando → convertendo → concluído).
- Interface nunca trava durante o download (thread separada).
- Metadados (título, artista) e capa do vídeo incorporados ao arquivo quando disponíveis.
- Não sobrescreve arquivos já existentes na pasta.
- Múltiplas instâncias do aplicativo podem rodar ao mesmo tempo.

## Estrutura

```
FiikHubDownloader/
├── app.py                        # Interface GTK4/libadwaita
├── downloader.py                 # Lógica de download (yt-dlp + ffmpeg)
├── i18n.py                       # Traduções (en, pt-BR, es)
├── run.sh                        # Executa o app no Linux (venv ou python do sistema)
├── run.bat                       # Executa o app no Windows (MSYS2)
├── install.sh                    # Instalador (Arch Linux) + atalho no menu
├── install.ps1                   # Instalador para Windows (MSYS2)
├── fiikhubdownloader.desktop.in  # Template do atalho desktop (Linux)
├── android/                      # App Android nativo (KivyMD + Buildozer)
├── assets/                       # Ícone (SVG + ICO)
├── requirements.txt              # Dependências pip (yt-dlp, mutagen)
└── LICENSE                       # MIT
```

## Solucionando problemas

- **Erro 403 ao baixar** — o YouTube bloqueia o client padrão do yt-dlp (`android_vr`) para alguns IPs. O aplicativo já contorna isso usando o client `web_embedded` (com fallback para `tv`, `android`, `web`, `mweb`). Se ainda assim falhar:
  1. Atualize o yt-dlp: `sudo pacman -Syu` (ou `pip install -U yt-dlp`).
  2. Use cookies do navegador na interface (resolve bloqueio de bot/login).
  3. Use uma VPN/IP residencial (IPs de datacenter são os mais bloqueados).
- **O seletor de pasta não abre** — ele usa o portal XDG do GTK4. Instale e ative `xdg-desktop-portal-gtk`:
  ```bash
  sudo pacman -S --needed xdg-desktop-portal-gtk
  ```
- **Erro de conversão FFmpeg** — verifique se `ffmpeg` está instalado.
- **"Este vídeo não está disponível"** — o vídeo é privado, removido ou restrito por região; nada pode ser feito pelo aplicativo.
- **A URL é validada** antes do download; URLs que não parecem do YouTube são recusadas com uma mensagem amigável.

## Licença

[MIT](LICENSE)
