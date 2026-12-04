# Genera el ejecutable portátil: dist\Envio Correos y SMS.exe
# Uso:  powershell -ExecutionPolicy Bypass -File compilar.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv .venv
    & $py -m pip install --upgrade pip
    & $py -m pip install pywebview pywin32 pyinstaller pillow
}

$extra = @("--add-data", "app\web;web")
if (Test-Path "tools\adb\adb.exe") {
    Write-Host "Incluyendo adb (modo cable USB)" -ForegroundColor Green
    $extra += @("--add-binary", "tools\adb\adb.exe;adb",
                "--add-binary", "tools\adb\AdbWinApi.dll;adb",
                "--add-binary", "tools\adb\AdbWinUsbApi.dll;adb")
} else {
    Write-Host "AVISO: no está tools\adb\adb.exe. El programa solo podrá usar el modo Wi-Fi." -ForegroundColor Yellow
    Write-Host "       Descarga platform-tools de https://developer.android.com/tools/releases/platform-tools" -ForegroundColor Yellow
    Write-Host "       y copia adb.exe, AdbWinApi.dll y AdbWinUsbApi.dll a tools\adb\" -ForegroundColor Yellow
}

& $py -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name "Envio Correos y SMS" `
    --icon "app\icono.ico" `
    --paths "app" `
    --hidden-import "win32timezone" `
    @extra `
    "app\main.py"

Write-Host ""
Write-Host "Listo: dist\Envio Correos y SMS.exe" -ForegroundColor Green
