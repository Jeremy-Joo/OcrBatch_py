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
| `full` (기본) | `--output-type pdf`, 재압축 없음. Ghostscript가 있으면 `--optimize 1`(무손실), 없으면 `0` | 원본 화질 100% 보존(파일 큼) |
| `small` | `--output-type pdfa` + `--optimize 3` | 용량 약 절반, 화질 약간 저하, PDF/A. **Ghostscript 필요** |

> ⚠ Ghostscript 10.6+ 는 JPEG 손상 버그가 있어 `small` 모드에서 경고합니다.
> 안전한 압축은 10.5.x 이하 권장.

## 사전 준비

1. **Python + OCRmyPDF**: `pip install ocrmypdf` (PATH 등록)
2. **Tesseract**: UB Mannheim 빌드 설치 — https://github.com/UB-Mannheim/tesseract/wiki
   설치 중 *Additional language data → Korean* 체크(또는 `kor.traineddata`를 tessdata 폴더에 추가)
3. **tessdata_best 모델** (용량 때문에 저장소에서 제외 — `D:\books\tessdata_best`에 배치):
   ```powershell
   mkdir "D:\books\tessdata_best"
   curl -L -o "D:\books\tessdata_best\kor.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/kor.traineddata
   curl -L -o "D:\books\tessdata_best\eng.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/eng.traineddata
   curl -L -o "D:\books\tessdata_best\osd.traineddata" https://github.com/tesseract-ocr/tessdata_best/raw/main/osd.traineddata
   ```
   (경로를 바꾸려면 `Program.cs`의 `BestTessdata` 상수 수정)
4. **Ghostscript**: `choco install ghostscript` — `small` 모드는 필수, `full` 모드는 있으면 무손실 최적화에 사용
5. **pngquant** (선택): https://pngquant.org/ — 실행파일을 PATH에 두면 압축 최적화에 사용
6. **jbig2enc** (선택): `jbig2.exe`를 PATH에 두면 흑백 책 고압축(ABBYY급). 없어도 동작
7. **.NET SDK 8** (빌드용): https://dotnet.microsoft.com/download

> 설치 확인: 새 PowerShell 창에서 `ocrmypdf --version`, `tesseract --version`,
> `gswin64c --version` 이 모두 동작하면 OK.

## 빌드 & 실행

```powershell
dotnet build -c Release
dotnet run -- <입력폴더> <출력폴더> [full|small]
```

- `입력폴더` : OCR 전 이미지 PDF들이 있는 폴더
- `출력폴더` : 결과 저장 위치(없으면 자동 생성, 같은 파일명으로 저장)
- 결과 파일이 이미 있으면 건너뛰므로 중단 후 재실행해도 안전

## 자주 겪는 문제

| 증상 | 원인 / 해결 |
|---|---|
| `tesseract ... language 'kor'` 오류 | `kor.traineddata` 미설치. Tesseract 재설치 시 Korean 체크, 또는 `tessdata_best` 경로 확인 |
| 텍스트가 깨짐 | 거의 항상 언어 데이터 문제. `kor`, `eng` 둘 다 있는지 확인 |
| 압축이 약함(용량 큼) | jbig2enc / pngquant 미설치. 둘 다 설치하면 개선 |
| 결과가 원본보다 큼 | 입력이 이미 압축된 파일이거나 무손실 스캔이 아닌 경우. 경고만 뜨고 결과는 유지됨 |
