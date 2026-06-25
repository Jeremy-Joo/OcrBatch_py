# RTX 3080 전용 PaddleOCR 엔진 (Ampere, cu126 빌드).
#   이 폴더는 RTX 30/40 (Ampere·Ada) 데스크톱 전용이다.
#   GPU(cu126)에서 동작하며, 혹시 GPU 인식이 안 되면 CPU로 폴백한다.
#   ※ RTX 50 (Blackwell, 예: 5060) 이라면 paddleocr_5060 폴더(cu129)를 쓰세요.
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
        print("[3080] CUDA GPU 없음 → CPU 사용")
        return _make_ocr('cpu'), 'cpu'

    name, cc = info
    print(f"[3080] GPU 감지: {name} (compute {cc[0]}.{cc[1]}, Ampere/Ada 가정)")
    try:
        ocr = _make_ocr('gpu')
        if _probe_ok(ocr):
            print("[3080] GPU 인식 검증 통과 → GPU 사용 (빠름)")
            return ocr, 'gpu'
        print("[3080] [!] GPU가 빈 결과 → CPU로 폴백")
        print("[3080]     cu126 빌드인지, NVIDIA 드라이버가 최신인지 확인하세요.")
        print("[3080]     (RTX 50 카드라면 이 폴더가 아니라 paddleocr_5060 을 쓰세요.)")
    except Exception as e:
        print(f"[3080] [!] GPU 초기화 실패 → CPU 폴백: {repr(e)[:160]}")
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
