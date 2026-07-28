# OcrBatch — 검색 가능한 PDF 만들기

스캔 PDF에 텍스트 레이어를 입혀 **검색 가능한 PDF**로 바꾸는 도구. 한+영 혼합 문서(주로 한글 책) 대상.

## ⚠️ 독립 파이프라인이 여러 개다

한 저장소 안에 **서로 독립적인 구현**이 들어 있다. 작업 전에 어느 쪽인지 확정할 것.

| 경로 | 내용 |
|---|---|
| `OcrBatch/` | C# 구현 (net8.0) |
| `paddleocr/` | PaddleOCR 파이프라인 |
| `paddleocr_5060/` | GeForce 5060M용 환경 |
| `paddleocr_3080/` | 3080Ti용 환경 |

`paddleocr_5060`과 `paddleocr_3080`은 **GPU별로 갈라진 환경**이다 —
requirements가 각각 다르므로 한쪽 수정을 다른 쪽에 그대로 옮기지 말 것.

## 실행

```
pip install -r paddleocr_5060/requirements.txt     # 해당 GPU 환경에 맞게
dotnet build OcrBatch/OcrBatch.csproj              # C# 쪽
```

## 주의

- **full 모드의 Ghostscript 무손실 최적화**가 들어가 있다. 압축 옵션을 바꾸면 화질이 손상될 수 있다.
- 설치/문제해결 문서는 README에 이관되어 있다. GPU 환경 문제는 거기부터 볼 것.
