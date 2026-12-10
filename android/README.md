# FiikHubDownloader para Android

APK nativo em Kivy + yt-dlp, na mesma linha do app desktop. Gerado com
[Buildozer](https://github.com/kivy/buildozer) + python-for-android.

## O que funciona

- Fila de downloads (adicione quantas URLs quiser, um por vez)
- Playlist inteira (modo playlist)
- Barra de progresso com velocidade
- Áudio em **M4A** (128k) ou **Opus** (melhor qualidade disponível)
- Vídeo **MP4** de até 720p/480p (arquivo único)
- Respostas `403`/indisponível com mensagem amigável

## Limitações (sem FFmpeg no aparelho)

- Sem conversão de formato: nada de MP3/FLAC/WAV (áudio sai como veio do YouTube)
- Vídeo limitado a 720p (1080p no YouTube só vem em streams separados que
  exigiriam merge via ffmpeg)
- Sem seletor de pasta: salva em `Android/data/com.fiikbr.fiikhubdownloader/files/Download`
  (visível pelo gerenciador de arquivos)
- Sem cookies de navegador
- Sem seleção item a item da playlist

## Requisitos para compilar

- JDK 17+ (testado com Temurin 21)
- Android SDK + NDK (testado com NDK 27.1 e platform-tools 37)
- `buildozer` (`pip install --user buildozer`)
- `cmake` (`pip install --user --break-system-packages cmake` ou do sistema)

## Passo a passo (Arch Linux)

```bash
pacman -S --needed cmake python python-virtualenv
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk          # ou seu JDK 17+
export ANDROID_SDK_ROOT=/caminho/para/android-sdk       # SDK com NDK instalado
export ANDROID_NDK_ROOT=$ANDROID_SDK_ROOT/ndk/27.1.12297006
# O hostpython (p4a) linka contra o OpenSSL do host; no Arch o
# OpenSSL 4.x não tem os símbolos antigos que o Python 3.14 ainda usa.
# Aponte para o openssl-3 (LTS) do Arch:
export PKG_CONFIG_PATH=/usr/lib/openssl-3/pkgconfig

buildozer android debug
```

Saída: `bin/fiikhubdownloader-1.0-arm64-v8a_x86_64-debug.apk` (~66 MB,
arm64 + x86_64).

### Notas de build (custaram sangue, economize o seu)

1. **`pip install -U pip` dentro do venv do python-for-android quebra o pip**
   (ficam arquivos 25.3 e 26.x misturados e `pip` para de funcionar
   com `ImportError: cannot import name 'capture_logging'`).
   Workaround: crie o venv antes, com o python do sistema, no caminho que o
   buildozer espera:
   `android/.buildozer/android/platform/build-arm64-v8a_x86_64/build/venv`
   (ou apenas rode de novo após apagar esse diretório; o buildozer o recria,
   mas pode corromper de novo. Mais seguro: manter um venv funcional).
2. **wheels `android_*` são rejeitados pelo `pip install` final** (bug do
   p4a: instala sem `--platform`). O patch está em
   `android/patches/p4a-pip-platform.patch` e pode ser aplicado ao checkout do
   python-for-android dentro do build:
   `cd android/.buildozer/android/platform/python-for-android && git apply ../../../patches/p4a-pip-platform.patch`
3. O `sdkmanager` atual (cmdline-tools 24) usa saída diferente do que o
   buildozer 1.6 espera; o build usa `android.skip_update = True` porque o
   SDK já está completo (build-tools 37, platforms 35/36/37, NDK 27.1).
4. Disco: o build completo leva alguns GB e precisa de ~6 GB livres.
   Apontar `.buildozer` e `GRADLE_USER_HOME` para um disco grande ajuda
   (o buildozer aceita symlink para `android/.buildozer`).
5. `git clone https://github.com/fiik-br/FiikHubDownloader.git` e qualquer
   pessoa com SDK/NDK configurado consegue reproduzir o APK.

## Estrutura

- `main.py` — o app (Kivy, UI única, fila com worker thread)
- `buildozer.spec` — config do APK (package `br.com.fiikbr.fiikhubdownloader`)
- `icon.png` — ícone (512×512, gerado de `../assets/Icon.svg`)
