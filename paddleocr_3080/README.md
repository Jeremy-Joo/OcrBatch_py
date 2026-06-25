# PaddleOCR 검색가능 PDF — **RTX 3080 전용** (Ampere/Ada, cu126)

이 폴더는 **RTX 30·40 시리즈(Ampere·Ada)** 데스크톱 전용이다.
PDF 각 페이지를 렌더링 → PaddleOCR(한글) → 원본 위에 투명 텍스트 레이어를
덧씌워 "검색 가능한 PDF"를 만든다.

> RTX 50 (Blackwell, 예: 5060) 노트북이라면 **`paddleocr_5060`** 폴더(cu129)를 쓰세요.

## 구성

| 파일 | 역할 |
|------|------|
| `setup.ps1` | Python 3.12 venv + **cu126** paddle 설치 + GPU 검증 (권장 설치) |
| `ocr_engine.py` | GPU 엔진 빌더(검증 통과 시 GPU, 실패 시 CPU 폴백) |
| `paddle_ocr_pdf.py` | PDF → 검색가능 PDF 변환 (메인) |
| `info.txt` | 변환할 PDF/폴더 목록 |

## 설치 (Python 3.12 필요)

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

수동: `py -3.12 -m venv .venv` → `.venv\Scripts\activate` →
`pip install paddlepaddle-gpu==3.0.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/` →
`pip install paddleocr pypdfium2 reportlab`

## 실행

`info.txt` 에 변환할 PDF/폴더를 적고:

```powershell
& .\.venv\Scripts\python.exe .\paddle_ocr_pdf.py
```

### info.txt 작성법

```
# '#' 줄·빈 줄 무시. 한 줄에 PDF 한 권 또는 폴더 한 개.
dpi=300
C:\book\Raw                        # 폴더 → 그 안의 모든 PDF 변환
C:\book\Raw | C:\book\Done         # 폴더 → 결과를 Done 폴더로
D:\scan\book1.pdf                  # 파일 하나 (옆에 book1_ocr.pdf)
D:\scan\book2.pdf | D:\out\b2.pdf  # 파일 하나, 출력 직접 지정
```

- 폴더 입력 시 이미 만든 `*_ocr.pdf` 는 다시 처리하지 않음 → 중단 후 재실행하면 이어서 됨
- 실행 중 콘솔에 권수·페이지 진행바·속도·잔여시간 표시

## 성능

RTX 3080(GPU): 대략 ~10분/권 (책 분량에 따라 다름).
