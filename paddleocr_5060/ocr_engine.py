# RTX 5060 전용 PaddleOCR 엔진 (Blackwell, cu129 빌드 필요).
#   이 폴더는 RTX 50 (Blackwell) 노트북 전용이다.
#   GPU 가속은 cu129 빌드에서만 동작한다(cu126이면 빈 결과 → CPU 폴백).
#   GPU 인식이 안 되면 CPU로 폴백하며, 설치할 cu129 명령을 콘솔에 안내한다.
#   ※ RTX 30/40 (Ampere·Ada, 예: 3080) 이라면 paddleocr_3080 폴더(cu126)를 쓰세요.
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

# Blackwell GPU 가속에 필요한 paddle 빌드(설치 안내용)
CU129_CMD = ('pip install "paddlepaddle-gpu==3.2.1" '
             '-i https://www.paddlepaddle.org.cn/packages/stable/cu129/')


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


def _build_cuda():
    """설치된 paddle 휠의 빌드 CUDA 버전 (major, minor). 못 구하면 None."""
    try:
        import paddle
        parts = paddle.version.cuda().split('.')
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except Exception:
        return None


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
        print("[5060] CUDA GPU 없음 → CPU 사용")
        return _make_ocr('cpu'), 'cpu'

    name, cc = info
    build = _build_cuda()
    build_str = f"cu{build[0]}{build[1]}" if build else "?"
    print(f"[5060] GPU 감지: {name} (compute {cc[0]}.{cc[1]}, Blackwell)")
    print(f"[5060] paddle 빌드: {build_str}")

    # Blackwell은 cu129(빌드 CUDA >= 12.9) 에서만 GPU 가속이 된다.
    if build is not None and build < (12, 9):
        print("[5060] [!] 이 빌드(cu129 미만)는 Blackwell GPU를 지원하지 못합니다.")
        print(f"[5060]     GPU 가속을 쓰려면 cu129 빌드를 설치하세요:")
        print(f"[5060]       pip uninstall -y paddlepaddle-gpu")
        print(f"[5060]       {CU129_CMD}")
        print("[5060]     (아래에서 실제 인식을 한 번 더 검증합니다)")

    try:
        ocr = _make_ocr('gpu')
        if _probe_ok(ocr):
            print("[5060] GPU 인식 검증 통과 → GPU 사용 (빠름)")
            return ocr, 'gpu'
        print("[5060] [!] GPU가 빈 결과 → CPU로 폴백")
        print(f"[5060]     cu129 빌드 설치로 해결될 수 있습니다:  {CU129_CMD}")
    except Exception as e:
        print(f"[5060] [!] GPU 초기화 실패 → CPU 폴백: {repr(e)[:160]}")
    return _make_ocr('cpu'), 'cpu'


if __name__ == '__main__':
    import time, glob
    ocr, dev = build_ocr()
    imgs = sys.argv[1:]
    for img in imgs:
        t = time.time()
        res = ocr.predict(input=img)
        texts = []
        for r in res:
            texts += list(r.get('rec_texts') or [])
        print(f"[{dev}] {os.path.basename(img)}: {time.time()-t:.1f}s, {len(texts)}줄 인식")
