# Product-owned CPython, not a system Python installer. Windows PowerShell 5.1+.
# Archive and SHA256: https://www.python.org/ftp/python/3.15.3/windows-3.15.3.json
# PythonCore / 3.15-64, regular GIL-enabled full runtime (NOT the embed ZIP).
$ErrorActionPreference = 'Stop'
$Version = '3.15.3'
$Sha256 = 'dbc2e800084e725942726e67cc8d9e65574b3c8287f3f09bb89429a8ac284307'
$Url = "https://www.python.org/ftp/python/$Version/python-$Version-amd64.zip"
$Root = Join-Path $env:LOCALAPPDATA "SIMC_Secondary_Optimizer\managed-python\$Version-amd64"
$Base = Join-Path $Root 'runtime'
$Venv = Join-Path $Root 'venv'
$BasePy = Join-Path $Base 'python.exe'
$VenvPy = Join-Path $Venv 'Scripts\python.exe'
$BaseSeal = Join-Path $Base '.ssfindout-runtime-sha256'
$Ready = Join-Path $Root 'ready.sha256'
$env:SSFO_MANAGED_BASE = $Base
$env:SSFO_MANAGED_VERSION = $Version
$Requirements = Join-Path $PSScriptRoot 'requirements-web.txt'

function Test-Seal([string]$Path) {
    return (Test-Path -LiteralPath $Path -PathType Leaf) -and ((Get-Content -LiteralPath $Path -Raw).Trim() -eq $Sha256)
}
function Test-Runtime([string]$Python, [switch]$Web) {
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { return $false }
    $code = "import sys,sysconfig,struct,os,pathlib; assert sys.implementation.name=='cpython' and sys.version.split()[0]==os.environ['SSFO_MANAGED_VERSION'] and sys.version_info.releaselevel=='final' and struct.calcsize('P')==8 and not sysconfig.get_config_var('Py_GIL_DISABLED'); assert pathlib.Path(sys.base_prefix).resolve()==pathlib.Path(os.environ['SSFO_MANAGED_BASE']).resolve()"
    if ($Web) { $code += "; assert sys.prefix!=sys.base_prefix; import fastapi,uvicorn,py7zr" }
    try { & $Python -I -c $code 2>&1 | Out-Null; return ($LASTEXITCODE -eq 0) }
    catch { return $false }
}
function Invoke-Checked([string]$Python, [string[]]$Arguments) {
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python command failed (exit $LASTEXITCODE)." }
}

$lock = $null
$work = $null
$exitCode = 0
try {
    $arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
    if ($arch -ne 'AMD64') { throw 'This recommended runtime is validated only for Windows x64. Use the compatibility launcher.' }
    if (-not (Test-Path -LiteralPath $Requirements -PathType Leaf)) { throw 'Missing requirements-web.txt. Extract the complete product ZIP.' }
    [void][IO.Directory]::CreateDirectory($Root)
    # Prevent two launch windows installing the same version concurrently.
    $lock = [IO.File]::Open((Join-Path $Root 'setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    if ((Test-Seal $Ready) -and (Test-Seal $BaseSeal) -and (Test-Runtime $VenvPy -Web)) {
        Write-Host "[READY] SSfindout managed Python $Version already available."
    } else {
        # A readiness marker is published only after base and web imports pass.
        if (Test-Path -LiteralPath $Ready) { Remove-Item -LiteralPath $Ready -Force }
        if (-not (Test-Path -LiteralPath $Base)) {
            $work = Join-Path $Root ('.stage-' + [guid]::NewGuid().ToString('N'))
            [void][IO.Directory]::CreateDirectory($work)
            $archive = Join-Path $work 'python.zip'
            $extracted = Join-Path $work 'runtime'
            $ProgressPreference = 'SilentlyContinue'
            # Per-process TLS only; do not change registry, PATH or machine settings.
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Write-Host "[DOWNLOAD] Official Python $Version (Windows x64)."
            Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $archive -TimeoutSec 180
            if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $Sha256) { throw 'Official Python archive SHA256 mismatch. No archive was executed.' }
            Write-Host "[VERIFIED] Python archive SHA256 $Sha256"
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [IO.Compression.ZipFile]::ExtractToDirectory($archive, $extracted)
            if (-not (Test-Path -LiteralPath (Join-Path $extracted 'python.exe') -PathType Leaf)) { throw 'Official runtime layout is not recognized.' }
            Set-Content -LiteralPath (Join-Path $extracted '.ssfindout-runtime-sha256') -Value $Sha256 -Encoding ASCII
            [IO.Directory]::Move($extracted, $Base)
        }
        if (-not (Test-Seal $BaseSeal) -or -not (Test-Runtime $BasePy)) { throw 'Existing managed runtime cannot be verified. It has been preserved; use compatibility mode.' }
        # Create at FINAL path: venv launchers and pyvenv.cfg are not relocatable.
        Invoke-Checked $BasePy @('-I','-m','venv',$Venv)
        Invoke-Checked $VenvPy @('-I','-m','pip','install','--disable-pip-version-check','--no-input','-r',$Requirements)
        if (-not (Test-Runtime $VenvPy -Web)) { throw 'Managed web runtime check failed.' }
        Set-Content -LiteralPath $Ready -Value $Sha256 -Encoding ASCII
        Write-Host "[READY] SSfindout managed Python $Version installed."
    }
} catch {
    Write-Host "[ERROR] Managed Python setup: $($_.Exception.Message)"
    $exitCode = 1
} finally {
    if ($work -and (Test-Path -LiteralPath $work)) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
    if ($lock) { $lock.Dispose() }
}
exit $exitCode
