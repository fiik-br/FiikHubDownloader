[app]

title = FiikHubDownloader
package.name = fiikhubdownloader
package.domain = br.com.fiikbr
source.dir = .
source.include_exts = py,png
version = 1.0

requirements = python3,kivy,yt-dlp

orientation = portrait
fullscreen = 0
icon.filename = icon.png
presplash.filename = icon.png

# Se o SDK/NDK do Android estiver em outro lugar, descomente e ajuste
# (nesta máquina de build: ~/.buildozer-android-sdk com symlinks):
# android.sdk_path = /caminho/do/android-sdk
# android.ndk_path = /caminho/do/android-sdk/ndk/<versao>

android.permissions = INTERNET, ACCESS_NETWORK_STATE, WAKE_LOCK
android.api = 35
android.minapi = 24
android.archs = arm64-v8a,x86_64
android.accept_sdk_license = True
# O sdkmanager novo usa formato de listagem diferente; os componentes ja estao instalados
android.skip_update = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
