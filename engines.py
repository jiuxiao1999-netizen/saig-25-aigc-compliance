import os,sys,threading,functools
import numpy as np
lock=threading.Lock()
@functools.lru_cache(1)
def rapid():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1,use_cls=False,det_limit_type="max")

@functools.lru_cache(3)
def backend(mode):
    if mode in ('vision','auto') and sys.platform=='darwin' and os.access('bin/vision_ocr',os.X_OK):
        return 'vision'
    try:
        with lock:rapid()
        return 'rapidocr'
    except Exception:
        return 'unavailable'

def engine():
    return backend(os.getenv('OCR_BACKEND','auto'))

def recognize(crop,i):
    w,h=crop.size
    with lock:
        rows,_=rapid()(np.asarray(crop.convert('RGB'))[:,:,::-1].copy(),use_cls=False)
    for box,t,c in rows or []:
        points=np.asarray(box)/[w,h]
        l,r=points.min(0)
        yield (i,t,float(c),float(l),float(r),*map(float,np.ptp(points,axis=0)))
