# ─────────────────────────────────────────────────────────────────────────────
# setup.ps1 — RTX 5060 (Blackwell, RTX 50) 전용 환경 구성.
#   Python 3.12 venv 생성 → cu129 paddle 설치 → 의존성 → GPU 검증.
#   ※ NVIDIA 드라이버가 CUDA 12.9+ 를 지원해야 한다(nvidia-smi 우측 상단 CUDA Version 확인).
#   실행(이 폴더에서):  powershell -ExecutionPolicy Bypass -File .\setup.ps1
# ─────────────────────────────────────────────────────────────────────────────
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $here '.venv'
$vpy  = Join-Path $venv 'Scripts\python.exe'

$CHANNEL = 'cu129'
$VER     = '3.2.1'

Write-Host "[5060] Python 3.12 확인..."
try { & py -3.12 --version *> $null } catch {}
if ($LASTEXITCODE -ne 0) {
    Write-Host "[5060] Python 3.12 가 없습니다. 먼저 설치:  winget install --id Python.Python.3.12 -e"
    exit 1
}

if (-not (Test-Path $vpy)) {
    Write-Host "[5060] 가상환경 생성: $venv"
    & py -3.12 -m venv $venv
} else {
    Write-Host "[5060] 기존 가상환경 사용: $venv"
}
& $vpy -m pip install --upgrade pip --quiet

Write-Host "[5060] 기존 paddle 제거(있으면)..."
& $vpy -m pip uninstall -y paddlepaddle paddlepaddle-gpu *> $null

Write-Host "[5060] paddlepaddle-gpu==$VER ($CHANNEL) 설치..."
& $vpy -m pip install "paddlepaddle-gpu==$VER" -i "https://www.paddlepaddle.org.cn/packages/stable/$CHANNEL/"
if ($LASTEXITCODE -ne 0) { Write-Host "[5060] paddle 설치 실패"; exit 1 }

Write-Host "[5060] paddleocr / pypdfium2 / reportlab 설치..."
& $vpy -m pip install paddleocr pypdfium2 reportlab
if ($LASTEXITCODE -ne 0) { Write-Host "[5060] 의존성 설치 실패"; exit 1 }

Write-Host "[5060] GPU 인식 검증 (Blackwell은 미검증 하드웨어이므로 결과 확인 필수)..."
& $vpy (Join-Path $here 'ocr_engine.py')

Write-Host ""
Write-Host "[5060] 완료. 실행:"
Write-Host "  & `"$vpy`" `"$(Join-Path $here 'paddle_ocr_pdf.py')`""
