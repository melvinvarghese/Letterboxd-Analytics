$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dist = Join-Path $repo 'dist'
$build = Join-Path $repo 'build'
$appVersion = (Get-Content -LiteralPath (Join-Path $repo 'VERSION') -Raw).Trim()
Push-Location $repo
try {
    & (Join-Path $PSScriptRoot 'build.ps1')
    if ($LASTEXITCODE -ne 0) { throw 'The Windows app build failed.' }

    $exe = Join-Path $dist 'LetterboxdAnalytics\LetterboxdAnalytics.exe'
    if (-not (Test-Path -LiteralPath $exe)) { throw 'The Windows app executable was not created.' }

    New-Item -ItemType Directory -Path $build -Force | Out-Null
    $webViewBootstrapper = Join-Path $build 'MicrosoftEdgeWebView2Setup.exe'
    Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $webViewBootstrapper
    $signature = Get-AuthenticodeSignature -FilePath $webViewBootstrapper
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Microsoft Corporation') {
        throw 'The downloaded WebView2 bootstrapper did not pass Microsoft signature verification.'
    }

    $portableZip = Join-Path $dist 'LetterboxdAnalytics-Windows-Portable-latest.zip'
    Compress-Archive -Path (Join-Path $dist 'LetterboxdAnalytics\*') -DestinationPath $portableZip -Force -CompressionLevel Optimal

    $compilerCandidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
        'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
        'C:\Program Files\Inno Setup 6\ISCC.exe'
    )
    $compilerCommand = Get-Command 'ISCC.exe' -ErrorAction SilentlyContinue
    $compiler = if ($compilerCommand) { $compilerCommand.Source } else { $compilerCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1 }
    if (-not $compiler) { throw 'Inno Setup 6 is required to build the installer. Install it with winget: winget install --id JRSoftware.InnoSetup -e -s winget' }

    & $compiler (Join-Path $PSScriptRoot 'installer.iss')
    if ($LASTEXITCODE -ne 0) { throw 'The Windows installer build failed.' }

    $latestSetup = Join-Path $dist "LetterboxdAnalytics-Setup-$appVersion.exe"
    foreach ($oldSetup in Get-ChildItem -LiteralPath $dist -File -Filter 'LetterboxdAnalytics-Setup-*.exe') {
        if ($oldSetup.FullName -ne $latestSetup) {
            $resolved = (Resolve-Path -LiteralPath $oldSetup.FullName).Path
            if (-not $resolved.StartsWith($dist + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "Refusing to remove a path outside dist: $resolved"
            }
            Remove-Item -LiteralPath $resolved -Force
        }
    }

    $legacyArtifacts = @(
        (Join-Path $dist '_internal'),
        (Join-Path $dist 'LetterboxdAnalytics.exe'),
        (Join-Path $dist 'LetterboxdAnalytics-Windows-Portable.zip')
    )
    foreach ($artifact in $legacyArtifacts) {
        if (Test-Path -LiteralPath $artifact) {
            $resolved = (Resolve-Path -LiteralPath $artifact).Path
            if (-not $resolved.StartsWith($dist + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "Refusing to remove a path outside dist: $resolved"
            }
            Remove-Item -LiteralPath $resolved -Recurse -Force
        }
    }

    Write-Output "Installer: $latestSetup"
    Write-Output "Portable ZIP: $portableZip"
} finally {
    Pop-Location
}
