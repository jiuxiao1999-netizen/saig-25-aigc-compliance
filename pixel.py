"""Blind luminance QIM on one orthonormal DCT coefficient per JPEG block."""
import hashlib, zlib
import numpy as np
from PIL import Image

u=np.arange(8)+.5
basis=np.outer(np.cos(np.pi*u/8),np.cos(np.pi*u/8))/4
step=24
bits=96

def payload(identifier):
    return b'MY25:'+hashlib.sha256(identifier.encode()).digest()[:4]

def transform(im, identifier=None):
    w,h=im.size
    x,y=w//8,h//8
    if x*y<bits*5:
        if identifier is None:return None
        raise ValueError('图片过小')
    rgb=np.asarray(im.convert('RGB')).copy() if identifier else None
    lum=np.asarray(im.convert('L'))
    if identifier:
        raw=payload(identifier)
        code=np.unpackbits(np.frombuffer(raw+zlib.crc32(raw).to_bytes(4,'big')[-3:],np.uint8))
    votes=np.zeros(bits)
    for row in range(0,y,64):
        n=min(64,y-row)
        area=np.s_[row*8:(row+n)*8,:x*8]
        blocks=lum[area].reshape(n,8,x,8).transpose(0,2,1,3)
        coeff=np.einsum('ijkl,kl->ij',blocks,basis)/step
        idx=np.arange(row*x,(row+n)*x).reshape(n,x)%bits
        if identifier:
            bit=code[idx]
            target=2*np.rint((coeff-bit)/2)+bit
            delta=np.rint(((target-coeff)*step)[:,:,None,None]*basis)
            delta=delta.transpose(0,2,1,3).reshape(n*8,x*8)
            rgb[area]=np.clip(rgb[area]+delta[:,:,None],0,255)
        else:
            votes+=np.bincount(idx.ravel(),weights=-np.cos(np.pi*coeff.ravel()),minlength=bits)
    if identifier:
        result=Image.fromarray(rgb)
        if 'A' in im.getbands() or 'transparency' in im.info:result.putalpha(im.convert('RGBA').getchannel('A'))
        return result
    data=np.packbits(votes>0).tobytes()
    if data.startswith(b'MY25:') and data[-3:]==zlib.crc32(data[:-3]).to_bytes(4,'big')[-3:]:
        return 'MY25:'+data[5:9].hex()
