import functools, math, os
from pathlib import Path
import numpy as np
from PIL import Image

MODEL_PATH = Path(os.getenv('SMAUG_MODEL_PATH', 'models/smaug_ai_detector.onnx'))

@functools.lru_cache(1)
def session():
    if not MODEL_PATH.is_file():
        return None
    try:
        import onnxruntime as ort
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = max(1, min(4, os.cpu_count() or 2))
        opts.inter_op_num_threads = 1
        return ort.InferenceSession(str(MODEL_PATH), sess_options=opts, providers=['CPUExecutionProvider'])
    except Exception:
        return None

def ready():
    return session() is not None

def _crops(im, n_crops=1):
    im = im.convert('RGB')
    w, h = im.size
    short = min(w, h)
    if short < 64:
        return None
    target = 576 if short >= 528 else 528
    scale = target / short
    nw, nh = max(528, round(w * scale)), max(528, round(h * scale))
    im = im.resize((nw, nh), Image.Resampling.BICUBIC)
    if n_crops == 1 or max(nw, nh) <= 560:
        x0, y0 = (nw - 528) // 2, (nh - 528) // 2
        crops = [im.crop((x0, y0, x0 + 528, y0 + 528))]
    elif nw >= nh:
        y0 = (nh - 528) // 2
        crops = [im.crop((x0, y0, x0 + 528, y0 + 528)) for x0 in (0, (nw - 528) // 2, nw - 528)]
    else:
        x0 = (nw - 528) // 2
        crops = [im.crop((x0, y0, x0 + 528, y0 + 528)) for y0 in (0, (nh - 528) // 2, nh - 528)]
    return np.stack([np.asarray(c, dtype=np.float32).transpose(2, 0, 1) / 255.0 for c in crops], axis=0)

def predict(im, deep=False):
    sess = session()
    if sess is None:
        return None
    default_crops = 3 if deep else int(os.getenv('SMAUG_CROPS', '1'))
    n_crops = max(1, min(3, default_crops))
    inp = _crops(im, n_crops)
    if inp is None:
        return None
    logits = sess.run(None, {'pixels': inp})[0]
    vals = [float(x) for x in np.ravel(logits)]
    mean_logit = sum(vals) / len(vals)
    max_logit = max(vals)
    mean_p = 1.0 / (1.0 + math.exp(-mean_logit))
    max_p = 1.0 / (1.0 + math.exp(-max_logit))
    score = round(max_p * 100, 1) if max_p >= 0.80 else round(max(mean_p, max_p) * 100, 1)
    level = '高' if (mean_p >= 0.50 or max_p >= 0.80) else '中' if max_p >= 0.25 else '低'
    return dict(
        model='Smaug-AI-Image-Detector (ONNX)',
        crops=n_crops,
        mean_pct=round(mean_p * 100, 1),
        max_pct=round(max_p * 100, 1),
        score=score,
        level=level,
    )
