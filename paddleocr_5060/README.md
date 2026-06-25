# PaddleOCR 검색가능 PDF — **RTX 5060 전용** (Blackwell, cu129)

이 폴더는 **RTX 50 시리즈(Blackwell)** 노트북 전용이다.
PDF 각 페이지를 렌더링 → PaddleOCR(한글) → 원본 위에 투명 텍스트 레이어를
덧씌워 "검색 가능한 PDF"를 만든다.

> RTX 30·40 (Ampere·Ada, 예: 3080) 데스크톱이라면 **`paddleocr_3080`** 폴더(cu126)를 쓰세요.

## ⚠ Blackwell 주의

- **반드시 `cu129` 빌드**라야 GPU 가속이 된다. `cu126` 빌드면 인식이 빈 결과가 되어
  CPU로 폴백한다(권당 수 시간). `ocr_engine.py` 가 이를 감지해 안내한다.
- **NVIDIA 드라이버가 CUDA 12.9+ 를 지원**해야 한다. `nvidia-smi` 우측 상단의
  `CUDA Version:` 이 12.9 이상인지 먼저 확인할 것(낮으면 드라이버 업데이트).
- 공식 문서 기준 RTX 5070은 검증됨, **5060은 미검증**이라 `setup.ps1` 실행 후
  "GPU 인식 검증 통과" 메시지가 실제로 뜨는지 꼭 확인할 것.

## 구성

| 파일 | 역할 |
|------|------|
| `setup.ps1` | Python 3.12 venv + **cu129** paddle 설치 + GPU 검증 (권장 설치) |
| `ocr_engine.py` | GPU 엔진 빌더(검증 통과 시 GPU, 실패 시 CPU 폴백 + cu129 안내) |
| `paddle_ocr_pdf.py` | PDF → 검색가능 PDF 변환 (메인) |
| `info.txt` | 변환할 PDF/폴더 목록 |

## 설치 (Python 3.12 필요)

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

수동: `py -3.12 -m venv .venv` → `.venv\Scripts\activate` →
`pip install paddlepaddle-gpu==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu129/` →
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

GPU(cu129)가 정상 동작하면 빠름. cu126/CPU 폴백 시 권당 수 시간으로 매우 느림.
