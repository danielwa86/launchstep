# Builds the LaunchStep firmware on Windows without make/Docker/WSL.
# Requires the portable ARM toolchain in .\toolchain (run .\setup-toolchain.ps1)
# and Python 3 for the hex -> sysex conversion.
#
# Output: build\launchstep.syx  (flash this - see README.md)

param([switch]$Clean)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

if ($Clean -and (Test-Path "$root\build")) {
    Remove-Item -Recurse -Force "$root\build"
}

# locate the cross toolchain: PATH first, then .\toolchain
$gccCmd = Get-Command arm-none-eabi-gcc -ErrorAction SilentlyContinue
if ($gccCmd) {
    $bin = Split-Path $gccCmd.Source
} else {
    $tc = Get-ChildItem "$root\toolchain\xpack-arm-none-eabi-gcc-*" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $tc) {
        throw "ARM toolchain not found. Run .\setup-toolchain.ps1 first."
    }
    $bin = Join-Path $tc.FullName 'bin'
}
$CC      = Join-Path $bin 'arm-none-eabi-gcc.exe'
$OBJCOPY = Join-Path $bin 'arm-none-eabi-objcopy.exe'
$SIZE    = Join-Path $bin 'arm-none-eabi-size.exe'

# locate Python 3 (avoiding the Windows Store python.exe alias stub)
$pyExe = $null
$pyArgs = @()
$pyLauncher = Get-Command py -ErrorAction SilentlyContinue
if ($pyLauncher) {
    & $pyLauncher.Source -3 --version *> $null
    if ($LASTEXITCODE -eq 0) {
        $pyExe = $pyLauncher.Source
        $pyArgs = @('-3')
    }
}
if (-not $pyExe) {
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        & $pythonCmd.Source --version *> $null
        if ($LASTEXITCODE -eq 0) {
            $pyExe = $pythonCmd.Source
        }
    }
}
if (-not $pyExe) { throw "Python 3 not found on PATH (needed for tools\hextosyx.py)." }

$sources = @(
    'src\app.c',
    'src\seq\clock.c',
    'src\seq\engine.c',
    'src\seq\store.c',
    'src\seq\ui.c'
)

# mirrors CFLAGS/LDFLAGS in the Makefile
$cflags = @(
    '-Os', '-Wall', '-Wextra', "-I$root", "-I$root\include", "-I$root\src",
    '-D_STM32F103RBT6_', '-D_STM3x_', '-D_STM32x_',
    '-mthumb', '-mcpu=cortex-m3', '-fsigned-char',
    '-DSTM32F10X_MD', '-DUSE_STDPERIPH_DRIVER', '-DHSE_VALUE=6000000UL',
    '-DCMSIS', '-DUSE_GLOBAL_CONFIG',
    '-ffunction-sections', '-std=c99', '-mlittle-endian'
)
$ldflags = @(
    "-T$root\stm32_flash.ld", '-u', '_start', '-u', '_Minimum_Stack_Size',
    '-mcpu=cortex-m3', '-mthumb', '-specs=nano.specs', '-specs=nosys.specs',
    '-nostdlib', '-Wl,-static', '-N', '-nostartfiles', '-Wl,--gc-sections'
)

$objects = @()
foreach ($src in $sources) {
    $obj = "$root\build\" + ($src -replace '\.c$', '.o')
    New-Item -ItemType Directory -Force (Split-Path $obj) | Out-Null

    Write-Host "CC  $src"
    & $CC -c @cflags -o $obj "$root\$src"
    if ($LASTEXITCODE) { throw "compile failed: $src" }
    $objects += $obj
}

$elf = "$root\build\launchstep.elf"
$hex = "$root\build\launchstep.hex"
$syx = "$root\build\launchstep.syx"

Write-Host "LD  $elf"
& $CC @ldflags -o $elf @objects "$root\lib\launchpad_pro.a"
if ($LASTEXITCODE) { throw "link failed" }

if (Test-Path $SIZE) {
    & $SIZE $elf
}

Write-Host "HEX $hex"
& $OBJCOPY -O ihex $elf $hex
if ($LASTEXITCODE) { throw "objcopy failed" }

Write-Host "SYX $syx"
& $pyExe @pyArgs "$root\tools\hextosyx.py" $hex $syx
if ($LASTEXITCODE) { throw "sysex conversion failed" }

$size = (Get-Item $syx).Length
Write-Host ""
Write-Host "OK: $syx ($size bytes)" -ForegroundColor Green
