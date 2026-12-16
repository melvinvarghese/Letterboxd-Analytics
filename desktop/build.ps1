$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $repo
try {
    python -m pip install -r requirements-desktop.txt
    python -m PyInstaller --noconfirm --clean --windowed --name LetterboxdAnalytics `
        --icon "assets/app-icon.ico" `
        --version-file "desktop/version-info.txt" `
        --add-data "index.html;." `
        --add-data "assets;assets" `
        --add-data "favicon.svg;." `
        --add-data "desktop/setup.html;desktop" `
        --collect-all webview `
        desktop/app.py
    Write-Output "Portable app folder: $repo\dist\LetterboxdAnalytics"
    Write-Output "Run LetterboxdAnalytics.exe from that folder or share the whole folder as a ZIP."
} finally {
    Pop-Location
}
