# ─────────────────────────────────────────────────────────────────────────────
# setup.ps1 — 이 PC의 그래픽카드를 감지해 알맞은 PaddlePaddle 빌드를 설치한다.
#
#   감지 → 채널 선택 → venv 생성 → 설치 → GPU 검증, 한 번에.
#
#   카드별 채널:
#     - Blackwell (RTX 50, compute 12.x)  → cu129  (paddlepaddle-gpu==3.2.1)
#     - Ampere/Ada/Turing 등              → cu126  (paddlepaddle-gpu==3.0.0)
#     - NVIDIA GPU 없음                    → CPU 빌드 (paddlepaddle)
#
#   실행(이 폴더에서):  powershell -ExecutionPolicy Bypass -File .\setup.ps1
# ─────────────────────────────────────────────────────────────────────────────

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $here '.venv'
$vpy  = Join-Path $venv 'Scripts\python.exe'

# 1) Python 3.12 확인
Write-Host "[setup] Python 3.12 확인..."
$py312 = $null
try { & py -3.12 --version *> $null; if ($LASTEXITCODE -eq 0) { $py312 = 'py -3.12' } } catch {}
if (-not $py312) {
    Write-Host "[setup] Python 3.12 가 없습니다. 먼저 설치하세요:"
    Write-Host "         winget install --id Python.Python.3.12 -e"
    exit 1
}

# 2) GPU 감지 (nvidia-smi 의 compute_cap 사용)
Write-Host "[setup] GPU 감지..."
$gpuName = ''; $cc = ''
$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($smi) {
    $line = (& nvidia-smi --query-gpu=name,compute_cap --format=csv,noheader 2>$null | Select-Object -First 1)
    if ($line) {
        $parts = $line -split ','
        $gpuName = $parts[0].Trim()
        if ($parts.Count -gt 1) { $cc = $parts[1].Trim() }
    }
}

# 3) 채널/버전 결정
if (-not $cc) {
    $channel = 'cpu'; $pkg = 'paddlepaddle'; $ver = ''
    Write-Host "[setup] NVIDIA GPU 없음 → CPU 빌드 설치"
} else {
    $major = [int]($cc -split '\.')[0]
    if ($major -ge 12) {
        $channel = 'cu129'; $pkg = 'paddlepaddle-gpu'; $ver = '3.2.1'
        Write-Host "[setup] $gpuName (compute $cc) = Blackwell → cu129 (paddlepaddle-gpu==$ver)"
    } else {
        $channel = 'cu126'; $pkg = 'paddlepaddle-gpu'; $ver = '3.0.0'
        Write-Host "[setup] $gpuName (compute $cc) → cu126 (paddlepaddle-gpu==$ver)"
    }
}

# 4) venv 생성
if (-not (Test-Path $vpy)) {
    Write-Host "[setup] 가상환경 생성: $venv"
    & py -3.12 -m venv $venv
} else {
    Write-Host "[setup] 기존 가상환경 사용: $venv"
}
& $vpy -m pip install --upgrade pip --quiet

# 5) paddle 설치 (기존 paddle 제거 후 알맞은 빌드로)
Write-Host "[setup] 기존 paddle 제거(있으면)..."
& $vpy -m pip uninstall -y paddlepaddle paddlepaddle-gpu *> $null

Write-Host "[setup] $pkg 설치 ($channel)..."
if ($channel -eq 'cpu') {
    & $vpy -m pip install $pkg
} else {
    & $vpy -m pip install "$pkg==$ver" -i "https://www.paddlepaddle.org.cn/packages/stable/$channel/"
}
if ($LASTEXITCODE -ne 0) { Write-Host "[setup] paddle 설치 실패"; exit 1 }

# 6) 공통 의존성
Write-Host "[setup] paddleocr / pypdfium2 / reportlab 설치..."
& $vpy -m pip install paddleocr pypdfium2 reportlab
if ($LASTEXITCODE -ne 0) { Write-Host "[setup] 의존성 설치 실패"; exit 1 }

# 7) 엔진/디바이스 검증
Write-Host "[setup] GPU 인식 검증 (ocr_engine.py)..."
& $vpy (Join-Path $here 'ocr_engine.py')

Write-Host ""
Write-Host "[setup] 완료. 실행:"
Write-Host "  & `"$vpy`" `"$(Join-Path $here 'paddle_ocr_pdf.py')`""
