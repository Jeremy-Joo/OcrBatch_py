# PaddleOCR 기반 "검색 가능한 PDF" 생성 파이프라인.
#   PDF 각 페이지를 렌더 → PaddleOCR(자동 GPU/CPU) → 원본 이미지 위에
#   투명 텍스트 레이어를 좌표에 맞춰 덧씌운다. (ocrmypdf의 PaddleOCR판)
#
#   실행 방식 2가지:
#   1) info.txt 방식(기본/권장):
#        python paddle_ocr_pdf.py
#        → 스크립트 옆 info.txt 에 적힌 PDF들을 순서대로 처리.
#        → 다른 목록 파일을 쓰려면:  python paddle_ocr_pdf.py 목록.txt
#   2) 직접 지정 방식(기존 호환):
#        python paddle_ocr_pdf.py 입력.pdf 출력.pdf [DPI]
#
#   진행 상황은 콘솔에 진행바(페이지 단위)와 전체 권수로 표시된다.
import os, sys, io, time
os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
os.environ.setdefault('PYTHONUTF8', '1')
try:
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

import numpy as np
import pypdfium2 as pdfium
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import ocr_engine

pdfmetrics.registerFont(TTFont('KOR', r'C:\Windows\Fonts\malgun.ttf'))

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


# ── 진행 표시 헬퍼 ───────────────────────────────────────────────────────────

def _hms(sec):
    sec = int(max(sec, 0))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _bar(frac, width=22):
    frac = max(0.0, min(1.0, frac))
    fill = int(round(frac * width))
    return "[" + "#" * fill + "-" * (width - fill) + "]"


def _progress(prefix, done, total, t0):
    """한 줄을 제자리에서 갱신하며 진행바/속도/잔여시간을 표시."""
    el = time.time() - t0
    rate = done / el if el > 0 else 0.0
    eta = (total - done) / rate if rate > 0 else 0.0
    line = (f"\r  {prefix} {_bar(done / total)} {done / total * 100:4.0f}%  "
            f"{done}/{total}쪽  {rate:4.1f}쪽/s  잔여 {_hms(eta)}   ")
    sys.stdout.write(line)
    sys.stdout.flush()


# ── 핵심 변환 ────────────────────────────────────────────────────────────────

def ocr_pdf(src, dst, ocr, dev, dpi=300, prefix=""):
    doc = pdfium.PdfDocument(src)
    n = len(doc)
    scale = dpi / 72.0
    c = None
    t0 = time.time()
    for i in range(n):
        page = doc[i]
        pil = page.render(scale=scale).to_pil().convert('RGB')
        W, H = pil.size
        pw, ph = W / scale, H / scale

        res = ocr.predict(input=np.array(pil))

        if c is None:
            c = canvas.Canvas(dst, pagesize=(pw, ph))
        else:
            c.setPageSize((pw, ph))

        # 배경: 원본 페이지 이미지(JPEG)
        buf = io.BytesIO(); pil.save(buf, 'JPEG', quality=85); buf.seek(0)
        c.drawImage(ImageReader(buf), 0, 0, width=pw, height=ph)

        # 투명 텍스트 레이어
        for r in res:
            texts = r.get('rec_texts') or []
            boxes = r.get('rec_boxes')
            if boxes is None:
                continue
            for text, b in zip(texts, boxes):
                if not text:
                    continue
                x1, y1, x2, y2 = (float(v) for v in b)
                fh = max((y2 - y1) / scale, 4.0)
                size = fh * 0.9
                to = c.beginText()
                to.setTextRenderMode(3)          # 3 = 안 보이게(투명)
                to.setFont('KOR', size)
                # 가로 폭을 박스에 맞춰 늘려/줄여 검색·드래그 정확도 향상
                tw = pdfmetrics.stringWidth(text, 'KOR', size) or 1.0
                box_w = (x2 - x1) / scale
                to.setHorizScale(max(min(box_w / tw * 100.0, 400.0), 10.0))
                to.setTextOrigin(x1 / scale, ph - y2 / scale)
                to.textOut(text)
                c.drawText(to)

        c.showPage()
        page.close()
        _progress(f"{prefix}{os.path.basename(src)} [{dev}]", i + 1, n, t0)
    c.save()
    print()  # 진행바 줄 마무리(개행)
    return n, time.time() - t0


# ── info.txt 파싱 ────────────────────────────────────────────────────────────

def _auto_out(src):
    base, _ = os.path.splitext(src)
    return base + "_ocr.pdf"


def _list_pdfs(folder):
    """폴더 안의 .pdf 들(최상위, 정렬). 이미 만든 *_ocr.pdf 는 제외."""
    out = []
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith('.pdf'):
            continue
        if name.lower().endswith('_ocr.pdf'):
            continue
        out.append(os.path.join(folder, name))
    return out


def _expand(src, out):
    """한 항목을 작업 목록으로 확장.
       - src 가 폴더면 그 안의 모든 PDF 를 처리.
         out 이 주어지면 출력 폴더로, 없으면 각 PDF 옆에 <이름>_ocr.pdf.
       - src 가 파일이면 단일 작업.
    """
    if os.path.isdir(src):
        jobs = []
        for pdf in _list_pdfs(src):
            if out:
                dst = os.path.join(out, os.path.basename(pdf))
            else:
                dst = _auto_out(pdf)
            jobs.append((pdf, dst))
        return jobs
    # 파일(또는 아직 존재 여부 모름) → 단일 작업
    return [(src, out or _auto_out(src))]


def parse_info(path):
    """info.txt → (jobs[(src,dst)], dpi). 잘못된 줄은 경고만 하고 건너뜀."""
    jobs, dpi = [], 300
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            low = line.lower()
            if low.startswith('dpi'):
                # dpi=400  또는  dpi 400
                num = ''.join(ch for ch in line if ch.isdigit())
                if num:
                    dpi = int(num)
                continue
            if '|' in line:
                src, out = (p.strip() for p in line.split('|', 1))
            else:
                src, out = line, None
            if not src:
                continue
            jobs.extend(_expand(src, out))
    return jobs, dpi


# ── 진입점 ───────────────────────────────────────────────────────────────────

def run_jobs(jobs, dpi):
    if not jobs:
        print("처리할 PDF가 없습니다. info.txt 에 경로를 한 줄씩 적어주세요.")
        print(f"  목록 파일: {os.path.join(SCRIPT_DIR, 'info.txt')}")
        return 1

    # 존재하지 않는 입력은 미리 걸러 사용자에게 알림
    valid = []
    for src, dst in jobs:
        if os.path.isfile(src):
            valid.append((src, dst))
        else:
            print(f"[건너뜀] 입력 파일을 찾을 수 없음: {src}")
    if not valid:
        print("유효한 입력 PDF가 없습니다. 경로를 확인하세요.")
        return 1

    ocr, dev = ocr_engine.build_ocr()
    print(f"[설정] device={dev}  dpi={dpi}  대상 {len(valid)}권\n")

    total_t = time.time()
    ok = 0
    for idx, (src, dst) in enumerate(valid, 1):
        out_dir = os.path.dirname(os.path.abspath(dst))
        os.makedirs(out_dir, exist_ok=True)
        print(f"[{idx}/{len(valid)}] ▶ {os.path.basename(src)}  →  {dst}")
        try:
            pages, el = ocr_pdf(src, dst, ocr, dev, dpi, prefix=f"({idx}/{len(valid)}) ")
            mb = os.path.getsize(dst) / 1024 / 1024
            print(f"   ✓ 완료: {pages}쪽, {mb:.1f} MB, {_hms(el)} 소요\n")
            ok += 1
        except Exception as e:
            print(f"\n   ✗ 실패: {os.path.basename(src)} — {repr(e)[:200]}\n")

    print("──────────────────────────────")
    print(f"전체 완료 {ok}/{len(valid)}권  (총 {_hms(time.time() - total_t)})")
    return 0 if ok == len(valid) else 2


def main(argv):
    # 1) 직접 지정 방식:  입력.pdf 출력.pdf [DPI]
    if len(argv) >= 2 and argv[0].lower().endswith('.pdf'):
        src, dst = argv[0], argv[1]
        dpi = int(argv[2]) if len(argv) > 2 else 300
        return run_jobs([(src, dst)], dpi)

    # 2) info.txt 방식:  (인자 없음) 또는  목록.txt
    info_path = argv[0] if argv else os.path.join(SCRIPT_DIR, 'info.txt')
    if not os.path.isfile(info_path):
        print(f"목록 파일이 없습니다: {info_path}")
        print("info.txt 를 만들고 변환할 PDF 경로를 한 줄씩 적어주세요.")
        return 1
    print(f"[목록] {info_path}")
    jobs, dpi = parse_info(info_path)
    return run_jobs(jobs, dpi)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
