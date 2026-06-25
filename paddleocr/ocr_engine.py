# PaddleOCR 엔진 빌더 — 실행 머신의 GPU를 확인하고, 설치된 paddle 빌드가 그
# 카드를 지원하는지 점검한 뒤, GPU에서 실제 인식이 되는지 검증한다(안 되면 CPU 폴백).
#   - RTX 3080 (Ampere, cc 8.6)  → cu126 빌드로 GPU 사용(빠름)
#   - RTX 5060 (Blackwell, cc 12) → cu129 빌드 필요. cu126이면 빈 결과 → CPU 폴백.
#     (이 경우 설치해야 할 cu129 명령을 콘솔에 안내한다.)
# build_ocr() -> (PaddleOCR, device_str)
import os, sys
os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
os.environ.setdefault('PYTHONUTF8', '1')
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

DET_MODEL = 'PP-OCRv5_mobile_det'
REC_MODEL = 'korean_PP-OCRv5_mobile_rec'


def _gpu_info():
    """CUDA 가능하면 (이름, (major,minor)) 반환, 아니면 None."""
    try:
        import paddle
        if not paddle.device.is_compiled_with_cuda():
            return None
        if paddle.device.cuda.device_count() == 0:
            return None
        return (paddle.device.cuda.get_device_name(0),
                paddle.device.cuda.get_device_capability(0))
    except Exception:
        return None


def _arch_name(cc):
    """compute capability → 사람이 읽는 아키텍처 이름."""
    return {
        (7, 5): "Turing (RTX 20)",
        (8, 0): "Ampere (A100)",
        (8, 6): "Ampere (RTX 30)",
        (8, 9): "Ada Lovelace (RTX 40)",
        (9, 0): "Hopper (H100)",
        (12, 0): "Blackwell (RTX 50)",
    }.get(tuple(cc), f"compute {cc[0]}.{cc[1]}")


def _build_cuda():
    """현재 설치된 paddle 휠이 빌드된 CUDA 버전 (major, minor). 못 구하면 None."""
    try:
        import paddle
        v = paddle.version.cuda()        # 예: '12.6'
        parts = v.split('.')
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except Exception:
        return None


def _build_matches_card(cc, build):
    """카드 아키텍처(cc)를 현재 paddle 빌드(build CUDA)가 지원할 가능성이 있는지.
       Blackwell(RTX 50, cc major>=12)은 CUDA 12.9(cu129) 이상 빌드에서만 동작.
       반환: (ok, 권장채널, 권장버전)"""
    if cc[0] >= 12:  # Blackwell
        ok = build is not None and build >= (12, 9)
        return ok, "cu129", "3.2.1"
    # Ampere/Ada/Turing 등 → cu126 빌드로 충분 (cu129도 가능)
    ok = build is not None
    return ok, "cu126", "3.0.0"


def _make_ocr(device):
    from paddleocr import PaddleOCR
    return PaddleOCR(
        lang='korean',
        text_detection_model_name=DET_MODEL,
        text_recognition_model_name=REC_MODEL,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
        device=device,
    )


def _probe_ok(ocr):
    """작은 한글 이미지를 만들어 GPU에서 글자가 실제로 인식되는지 검증."""
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    img = Image.new('RGB', (720, 130), 'white')
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 48)
    except Exception:
        font = ImageFont.load_default()
    draw.text((20, 35), '한글 인식 테스트 ABC123', fill='black', font=font)
    res = ocr.predict(input=np.array(img))
    for r in res:
        if r.get('rec_texts'):
            return True
    return False


def build_ocr():
    info = _gpu_info()
    if info is None:
        print("[engine] CUDA GPU 없음 → CPU 사용")
        return _make_ocr('cpu'), 'cpu'

    name, cc = info
    build = _build_cuda()
    arch = _arch_name(cc)
    build_str = f"cu{build[0]}{build[1]}" if build else "?"
    print(f"[engine] GPU 감지: {name} / {arch} (compute {cc[0]}.{cc[1]})")
    print(f"[engine] paddle 빌드: CUDA {build[0]}.{build[1] if build else ''} ({build_str})"
          if build else "[engine] paddle 빌드: CUDA 버전 확인 불가")

    ok, channel, version = _build_matches_card(cc, build)
    if not ok:
        # 빌드↔카드 불일치(주로 RTX 50을 cu126 빌드로 돌릴 때) → 미리 경고
        print(f"[engine] [!] 이 빌드는 {arch} GPU를 지원하지 못할 가능성이 높습니다.")
        print(f"[engine]     GPU 가속을 쓰려면 {channel} 빌드를 설치하세요:")
        print(f"[engine]       pip uninstall -y paddlepaddle-gpu")
        print(f"[engine]       pip install \"paddlepaddle-gpu=={version}\" "
              f"-i https://www.paddlepaddle.org.cn/packages/stable/{channel}/")
        print(f"[engine]     (아래에서 실제 인식을 한 번 더 검증합니다)")

    try:
        ocr = _make_ocr('gpu')
        if _probe_ok(ocr):
            print("[engine] GPU 인식 검증 통과 → GPU 사용 (빠름)")
            return ocr, 'gpu'
        print(f"[engine] [!] GPU가 빈 결과({arch} 미지원 빌드로 추정) → CPU로 폴백")
        if ok:  # 빌드는 맞다고 봤는데도 실패 → 채널 안내라도 남김
            print(f"[engine]     필요시 {channel} 빌드(=={version})로 재설치해 보세요.")
    except Exception as e:
        print(f"[engine] [!] GPU 초기화 실패 → CPU 폴백: {repr(e)[:160]}")
    return _make_ocr('cpu'), 'cpu'


if __name__ == '__main__':
    import sys, time, glob
    ocr, dev = build_ocr()
    imgs = sys.argv[1:] or sorted(glob.glob(r'D:\books\paddleocr\samples\p*.jpg'))[:1]
    for img in imgs:
        t = time.time()
        res = ocr.predict(input=img)
        texts = []
        for r in res:
            texts += list(r.get('rec_texts') or [])
        print(f"[{dev}] {img.split(os.sep)[-1]}: {time.time()-t:.1f}s, {len(texts)}줄 인식")
