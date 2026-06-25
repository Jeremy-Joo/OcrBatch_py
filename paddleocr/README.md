# PaddleOCR 검색가능 PDF 파이프라인

PDF 각 페이지를 렌더링한 뒤 PaddleOCR(한글)로 인식하고, 원본 이미지 위에
좌표가 맞는 **투명 텍스트 레이어**를 덧씌워 "검색 가능한 PDF"를 만든다.
(OCRmyPDF의 PaddleOCR 버전)

## 구성

| 파일 | 역할 |
|------|------|
| `setup.ps1` | **그래픽카드 자동 감지 → 맞는 paddle 빌드 설치 → GPU 검증** (권장 설치 방법) |
| `ocr_engine.py` | GPU 감지 + 빌드↔카드 적합성 점검 + 인식 검증 → 안 되면 CPU 폴백 |
| `paddle_ocr_pdf.py` | PDF → 검색가능 PDF 변환 파이프라인(메인) |
| `requirements.txt` | 의존성(참고용; paddle 빌드는 카드별로 다름 — 아래 표 참고) |

## 설치 (Python 3.12 필요)

### 방법 A — 자동 (권장)

이 PC의 GPU를 감지해 알맞은 paddle 빌드를 설치하고 GPU 인식까지 검증한다:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

### 방법 B — 수동

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
# ↓ 카드에 맞는 paddle 빌드 한 줄 선택:
#   Ampere/Ada (RTX 30·40):  pip install paddlepaddle-gpu==3.0.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/
#   Blackwell  (RTX 50)    :  pip install paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu129/
pip install paddleocr pypdfium2 reportlab
```

### 카드별 paddle 빌드

| 그래픽카드 | 아키텍처 | 채널 | 권장 버전 |
|-----------|---------|------|----------|
| RTX 30 (예: 3080) | Ampere (cc 8.6) | `cu126` | 3.0.0 |
| RTX 40 | Ada (cc 8.9) | `cu126` | 3.0.0 |
| **RTX 50 (예: 5060)** | **Blackwell (cc 12.x)** | **`cu129`** | **3.2.1** |
| GPU 없음 | — | CPU (`paddlepaddle`) | — |

> ⚠ Blackwell(RTX 50)은 `cu126` 빌드에서 **빈 결과 → CPU 폴백**이 됩니다. 반드시 `cu129` 빌드를 쓰세요.
> `ocr_engine.py` 가 카드와 설치된 빌드를 비교해, 안 맞으면 설치할 명령을 콘솔에 안내합니다.
>
> 첫 실행 시 한글 OCR 모델(det/rec)은 자동 다운로드됩니다.

## 실행

```powershell
# 엔진/디바이스 점검 (작은 한글 이미지로 GPU 인식 검증)
python ocr_engine.py

# 방식 1) info.txt 목록 방식 (권장) — info.txt 에 PDF 경로를 한 줄씩 적고:
python paddle_ocr_pdf.py
python paddle_ocr_pdf.py 다른목록.txt   # 목록 파일을 직접 지정

# 방식 2) 경로 직접 지정 (기존 호환)
python paddle_ocr_pdf.py 입력.pdf 출력.pdf
python paddle_ocr_pdf.py 입력.pdf 출력.pdf 400   # DPI 지정
```

### info.txt 작성법

스크립트 옆 `info.txt` 에 변환할 PDF 를 **한 줄에 한 권**씩 적는다.

```
# '#' 줄과 빈 줄은 무시.
dpi=300
C:\book\Raw                        # 폴더 → 그 안의 모든 PDF 변환
C:\book\Raw | C:\book\Done         # 폴더 → 결과를 Done 폴더로 저장
D:\scan\book1.pdf                  # 파일 하나 (옆에 book1_ocr.pdf)
D:\scan\book2.pdf | D:\out\b2.pdf  # 파일 하나, 출력 직접 지정
```

- **폴더 적기** → 그 안의 모든 PDF 변환(최상위만, 하위폴더 제외). 이미 만든 `*_ocr.pdf`는 다시 처리하지 않음
- **파일만 적기** → 결과는 같은 폴더에 `<원본이름>_ocr.pdf`
- **`입력 | 출력`** → 출력 직접 지정(입력이 파일이면 출력 파일, 폴더면 출력 폴더)
- **`dpi=400`** 줄로 해상도 변경(기본 300)
- 경로에 공백/한글이 있어도 따옴표 불필요(줄 전체가 경로)

실행 중 콘솔에 **권수( [1/3] )와 페이지 진행바·속도·잔여시간**이 표시된다.

```
[2/3] ▶ book2.pdf  →  D:\out\book2_검색가능.pdf
  (2/3) book2.pdf [gpu] [############----------]  55%  70/126쪽   2.1쪽/s  잔여 00:27
```

## 디바이스 선택 동작

- **CUDA 없음** → CPU 사용
- **CUDA 있음 + 인식 검증 통과**(예: RTX 3080, Ampere) → GPU 사용(빠름)
- **CUDA 있음 + 빈 결과**(예: RTX 5060, Blackwell — Windows paddle cu126 미지원) → CPU 폴백

## 성능 (대략)

- 데스크톱 GPU: ~10분/권
- 노트북 CPU: ~5–6시간/권

GPU 가속이 필요하면 `requirements.txt`의 `paddlepaddle`를 GPU 빌드로 교체하세요.
