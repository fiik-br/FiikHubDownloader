# Instalador do FiikHubDownloader para Windows (MSYS2 / UCRT64).
# Uso: clique com o botao direito > "Executar com o PowerShell"
#   ou: powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = "Stop"

Write-Host "== FiikHubDownloader - instalador Windows ==" -ForegroundColor Cyan

# 1) Localiza (ou instala) o MSYS2
$msysRoot = $null
foreach ($c in @("C:\msys64", "$env:ProgramFiles\msys2")) {
    if (Test-Path "$c\usr\bin\bash.exe") { $msysRoot = $c; break }
}

if (-not $msysRoot) {
    Write-Host "MSYS2 nao encontrado." -ForegroundColor Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Host "Instalando o MSYS2 via winget..."
        winget install --id MSYS2.MSYS2 -e --accept-source-agreements --accept-package-agreements
        if (Test-Path "C:\msys64\usr\bin\bash.exe") {
            $msysRoot = "C:\msys64"
        } else {
            Write-Host "A instalacao do MSYS2 nao foi concluida. Instale manualmente em https://www.msys2.org/ e rode este script de novo." -ForegroundColor Red
            exit 1
        }
    } else {
        Write-Host "winget nao disponivel. Instale o MSYS2 manualmente em https://www.msys2.org/ (em C:\msys64) e rode este script de novo." -ForegroundColor Red
        exit 1
    }
}
Write-Host "MSYS2 em: $msysRoot"

$bash = Join-Path $msysRoot "usr\bin\bash.exe"

# 2) Instala as dependencias no ambiente UCRT64
$pkgs = "mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-python-gobject " +
        "mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-libadwaita " +
        "mingw-w64-ucrt-x86_64-ffmpeg mingw-w64-ucrt-x86_64-yt-dlp " +
        "mingw-w64-ucrt-x86_64-python-mutagen"
Write-Host "Instalando pacotes (pode demorar alguns minutos)..."
& $bash -lc "pacman -Sy --noconfirm --needed $pkgs"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Falha ao instalar os pacotes com pacman. Veja a saida acima." -ForegroundColor Red
    exit 1
}

# 3) Verifica se o ambiente esta funcional
$check = & $bash -lc "python -c 'import gi; gi.require_version(\"Gtk\",\"4.0\"); gi.require_version(\"Adw\",\"1\"); import yt_dlp; print(\"ok\")'"
if ($check -match "ok") {
    Write-Host "Dependencias instaladas com sucesso."
} else {
    Write-Host "A verificacao falhou. Rode manualmente: $bash -lc 'python -c \"import gi; print(1)\"'" -ForegroundColor Red
    exit 1
}

# 4) Atalho na area de trabalho (opcional)
try {
    $ws = New-Object -ComObject WScript.Shell
    $desktop = [Environment]::GetFolderPath("Desktop")
    $shortcut = $ws.CreateShortcut((Join-Path $desktop "FiikHubDownloader.lnk"))
    $shortcut.TargetPath = Join-Path $PSScriptRoot "run.bat"
    $shortcut.WorkingDirectory = $PSScriptRoot
    $shortcut.IconLocation = Join-Path $PSScriptRoot "assets\icon.ico"
    $shortcut.Description = "Baixe audios e videos do YouTube"
    $shortcut.Save()
    Write-Host "Atalho criado na area de trabalho."
} catch {
    Write-Host "Nao foi possivel criar o atalho (nao e obrigatorio)." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Pronto! Execute com:  .\run.bat" -ForegroundColor Green
