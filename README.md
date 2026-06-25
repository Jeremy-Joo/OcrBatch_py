# OCR 프로젝트 — 검색 가능한 PDF 만들기

스캔 PDF에 텍스트 레이어를 입혀 **검색 가능한 PDF**로 바꾸는 두 개의 독립
파이프라인. 한+영 혼합 문서(주로 한글 책) 대상.

| 파이프라인 | 위치 | 엔진 | 정확도 | 속도 |
|-----------|------|------|--------|------|
| **Tesseract** | [`OcrBatch/`](OcrBatch/) | OCRmyPDF + tessdata_best (C#) | 좋음 | ~38분/권 (16코어) |
| **PaddleOCR (3080)** | [`paddleocr_3080/`](paddleocr_3080/) | PP-OCRv5 한글, **cu126** (Python) | 더 높음 | GPU ~10분/권 |
| **PaddleOCR (5060)** | [`paddleocr_5060/`](paddleocr_5060/) | PP-OCRv5 한글, **cu129** (Python) | 더 높음 | GPU(정상 시) 빠름 |

각 폴더의 README에 설치·실행법이 있습니다.

### PaddleOCR 폴더는 그래픽카드별로 분리됨

paddle 빌드가 카드 아키텍처마다 달라, **사용할 PC의 GPU에 맞는 폴더 하나만** 쓴다:

| 그래픽카드 | 폴더 | paddle 빌드 |
|-----------|------|------------|
| RTX 30·40 (예: 3080) — Ampere/Ada | `paddleocr_3080/` | cu126 (3.0.0) |
| RTX 50 (예: 5060) — Blackwell | `paddleocr_5060/` | cu129 (3.2.1) |

각 폴더에서 `setup.ps1` 을 실행하면 그 카드에 맞는 환경이 구성된다.

## 빠른 시작

- **Tesseract (C#)**: `OcrBatch/README.md` — `dotnet run -- <입력폴더> <출력폴더> [full|small]`
- **PaddleOCR (데스크톱 3080)**: `paddleocr_3080/` 에서 `setup.ps1` → `info.txt` 작성 → `python paddle_ocr_pdf.py`
- **PaddleOCR (노트북 5060)**: `paddleocr_5060/` 에서 `setup.ps1` → `info.txt` 작성 → `python paddle_ocr_pdf.py`

## 저장소에서 제외한 것 (.gitignore)

용량/머신 종속이라 커밋하지 않음 — 각 README 안내대로 재생성:

- Python 가상환경 `.venv/` (~3GB)
- C# 빌드 산출물 `bin/`, `obj/`
- `tessdata_best/` 고정밀 모델 (OcrBatch README의 curl 명령으로 다운로드)
- 샘플 이미지 `samples/`, 생성된 PDF, 로그
