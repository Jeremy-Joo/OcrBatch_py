# OcrBatch — Tesseract(OCRmyPDF) 일괄 처리

폴더 안의 PDF들을 순회하며 OCRmyPDF로 "검색 가능한 PDF"를 일괄 생성한다.
고정밀 `tessdata_best` 한글/영문 모델 + `--redo-ocr`로 기존 저품질 OCR
레이어까지 지우고 재인식한다. 진행도/ETA 표시 포함.

## 동작 요약

- 언어: `kor+eng`
- `tessdata_best` 고정밀 모델 강제(`TESSDATA_PREFIX`)
- `--redo-ocr` : 기존 OCR 레이어 제거 후 재인식
- `--rotate-pages` : 뒤집힌 페이지 자동 회전(osd)

## 출력 모드 (정확도와 무관 · 용량 vs 화질만 다름)

| 모드 | 동작 | 특징 |
|------|------|------|
| `full` (기본) | `--output-type pdf`, 재압축 없음 | 원본 화질 100% 보존(파일 큼) |
| `small` | `--output-type pdfa` + `--optimize 3` | 용량 약 절반, 화질 약간 저하, PDF/A. **Ghostscript 필요** |

> ⚠ Ghostscript 10.6+ 는 JPEG 손상 버그가 있어 `small` 모드에서 경고합니다.
> 안전한 압축은 10.5.x 이하 권장.

## 사전 준비

1. **OCRmyPDF**: `pip install ocrmypdf` (PATH 등록)
2. **tessdata_best 모델** (용량 때문에 저장소에서 제외 — `D:\books\tessdata_best`에 배치):
   ```powershell
   mkdir "D:\books\tessdata_best"
   curl -L -o "D:\books\tessdata_best\kor.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/kor.traineddata
   curl -L -o "D:\books\tessdata_best\eng.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/eng.traineddata
   curl -L -o "D:\books\tessdata_best\osd.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/osd.traineddata
   ```
   (경로를 바꾸려면 `Program.cs`의 `BestTessdata` 상수 수정)
3. **Ghostscript** (`small` 모드만): `choco install ghostscript`

## 빌드 & 실행

```powershell
dotnet build -c Release
dotnet run -- <입력폴더> <출력폴더> [full|small]
```
