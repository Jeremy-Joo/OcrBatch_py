# ─────────────────────────────────────────────────────────────────────────────
# setup.ps1 — RTX 3080 (Ampere/Ada, RTX 30·40) 전용 환경 구성.
#   Python 3.12 venv 생성 → cu126 paddle 설치 → 의존성 → GPU 검증.
#   실행(이 폴더에서):  powershell -ExecutionPolicy Bypass -File .\setup.ps1
# ─────────────────────────────────────────────────────────────────────────────
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $here '.venv'
$vpy  = Join-Path $venv 'Scripts\python.exe'

$CHANNEL = 'cu126'
$VER     = '3.0.0'

Write-Host "[3080] Python 3.12 확인..."
try { & py -3.12 --version *> $null } catch {}
if ($LASTEXITCODE -ne 0) {
    Write-Host "[3080] Python 3.12 가 없습니다. 먼저 설치:  winget install --id Python.Python.3.12 -e"
    exit 1
}

if (-not (Test-Path $vpy)) {
    Write-Host "[3080] 가상환경 생성: $venv"
    & py -3.12 -m venv $venv
} else {
    Write-Host "[3080] 기존 가상환경 사용: $venv"
}
& $vpy -m pip install --upgrade pip --quiet

Write-Host "[3080] 기존 paddle 제거(있으면)..."
& $vpy -m pip uninstall -y paddlepaddle paddlepaddle-gpu *> $null

Write-Host "[3080] paddlepaddle-gpu==$VER ($CHANNEL) 설치..."
& $vpy -m pip install "paddlepaddle-gpu==$VER" -i "https://www.paddlepaddle.org.cn/packages/stable/$CHANNEL/"
if ($LASTEXITCODE -ne 0) { Write-Host "[3080] paddle 설치 실패"; exit 1 }

Write-Host "[3080] paddleocr / pypdfium2 / reportlab 설치..."
& $vpy -m pip install paddleocr pypdfium2 reportlab
if ($LASTEXITCODE -ne 0) { Write-Host "[3080] 의존성 설치 실패"; exit 1 }

Write-Host "[3080] GPU 인식 검증..."
& $vpy (Join-Path $here 'ocr_engine.py')

Write-Host ""
Write-Host "[3080] 완료. 실행:"
Write-Host "  & `"$vpy`" `"$(Join-Path $here 'paddle_ocr_pdf.py')`""
