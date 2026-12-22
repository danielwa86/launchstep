# Downloads the portable xPack GNU ARM Embedded toolchain into .\toolchain.
# No system-wide installation, no PATH changes - delete .\toolchain to remove.

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

$version = '15.2.1-1.1'
$name = "xpack-arm-none-eabi-gcc-$version"
$zipName = "$name-win32-x64.zip"
$baseUrl = "https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/download/v$version"
$dest = Join-Path "$root\toolchain" $name

if (Test-Path "$dest\bin\arm-none-eabi-gcc.exe") {
    Write-Host "Toolchain already present in .\toolchain\$name"
    exit 0
}

$zip = Join-Path $env:TEMP $zipName
$tmpExtract = Join-Path $env:TEMP ("extract-" + [guid]::NewGuid().ToString('N'))

try {
    Write-Host "Downloading $zipName (~335 MB)..."
    curl.exe -L --fail -o $zip "$baseUrl/$zipName"
    if ($LASTEXITCODE) { throw "download failed" }

    Write-Host "Verifying checksum..."
    $shaLine = curl.exe -L --fail --silent "$baseUrl/$zipName.sha"
    if ($LASTEXITCODE) { throw "checksum download failed" }
    $expected = ($shaLine.Trim() -split '\s+')[0].ToLower()
    $actual = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
    if ($expected -ne $actual) { throw "SHA256 mismatch - aborting" }

    Write-Host "Extracting to .\toolchain (takes a minute)..."
    New-Item -ItemType Directory -Force "$root\toolchain" | Out-Null
    Expand-Archive -Path $zip -DestinationPath $tmpExtract -Force

    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Move-Item -Path (Join-Path $tmpExtract $name) -Destination $dest
} finally {
    Remove-Item -Force $zip -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $tmpExtract -ErrorAction SilentlyContinue
}

Write-Host "Done. Build with: .\build.ps1" -ForegroundColor Green
