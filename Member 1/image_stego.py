from __future__ import annotations
import argparse
from dataclasses import asdict, dataclass
from getpass import getpass
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import struct
import warnings
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE = 40 * 1024 * 1024
MAX_PIXELS = 25_000_000
MAX_MSG = 2 * 1024 * 1024
FORMATS = ('PNG','BMP','JPEG','HEIF')
MAGIC = b'ILAB'
VERSION = 1
_HEADER = struct.Struct('>4sBBBI16s12s')
HEADER_BYTES = _HEADER.size + 4
STEP = 48                 # JPEG mode: spacing of the quantisation-index-modulation grid (in DCT units)
HDR_REPEATS = 3
BODY_REPEATS = 2
JPEG_QUALITY = 98         # quality of the JPEG file the website hands out (the message sits far above its rounding noise)
MESSENGER_MAX_SIDE = 1024 # chat apps (WhatsApp ~1600 px, Telegram 1280 px, Instagram 1080 px) shrink bigger photos, which
                          # would destroy any hidden message; a picture this small is only re-compressed, never resized
_JPEG_FREQS = (10, 17, 11, 25)   # the four mid/low-frequency AC positions of every 8x8 luminance block that carry data
_ROOT = Path(__file__).resolve().parent
_HEIF_BRANDS = {b'heic',b'heix',b'hevc',b'hevx',b'heim',b'heis',b'hevm',b'hevs',b'mif1',b'msf1'}
try:
    from pillow_heif import register_heif_opener
except ImportError:
    _PIL_HEIF = False
else:
    register_heif_opener(thumbnails=False, depth_images=False, aux_images=False)
    _PIL_HEIF = True

class StegoError(ValueError): pass
class ImageError(StegoError): pass
class CapacityError(StegoError): pass
class PayloadError(StegoError): pass
class NoPayloadError(PayloadError): pass   # the picture simply holds no message of ours (clean, edited, resized or re-compressed)
class PasswordError(StegoError): pass
class DependencyError(StegoError): pass

@dataclass(frozen=True)
class Capacity:
    input_format: str
    output_format: str
    mode: str
    width: int
    height: int
    max_message_bytes: int
    encrypted: bool
    can_embed: bool
    jpeg_normalized: bool

@dataclass(frozen=True)
class EmbedResult:
    image: bytes
    output_format: str
    media_type: str
    mode: str
    message_bytes: int
    capacity_bytes: int
    jpeg_normalized: bool

@dataclass(frozen=True)
class Quality:
    mse: float
    psnr_db: float | None
    changed_rgb_fraction: float
    width: int
    height: int
    resized_cover: bool = False


def _to_8bit(im):
    a = np.asarray(im, dtype=np.float64)
    top = float(a.max()) if a.size else 0.0
    if top > 65535: a = a / top * 255
    elif top > 255: a = a / 257
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), 'L')


def _validate_blob(data):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_FILE:
        raise ImageError('Expected nonempty image bytes up to 40 MiB.')

# Opens photo, checks format and size, and corrects its orientation
def _load(data: bytes):
    _validate_blob(data)
    header = data[:256]
    heif = header[4:8] == b'ftyp' and any(header[i:i+4] in _HEIF_BRANDS for i in range(8,len(header),4) if i != 12)
    try:
        if heif and not _PIL_HEIF:
            from support.heic_native import decode
            return decode(data, MAX_PIXELS), 'HEIF', 1
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as im:
                fmt = im.format
                if fmt == 'MPO':          # many phones save JPEG with extra preview frames; the first frame is the photo
                    fmt = 'JPEG'
                if fmt not in FORMATS:
                    raise ImageError(f'Unsupported image type: {fmt}. Use PNG, BMP, JPEG or HEIC/HEIF.')
                if im.width*im.height > MAX_PIXELS or max(im.size)>12000:
                    raise ImageError('Image exceeds 25 megapixels or 12,000 pixels on one side.')
                if fmt not in ('HEIF', 'JPEG') and getattr(im, 'n_frames', 1) != 1:
                    raise ImageError('Only still images are supported.')
                orientation = im.getexif().get(274, 1)
                norm = ImageOps.exif_transpose(im)
                if norm.mode in ('I;16','I;16L','I;16B','I;16N','I','F'):   # 16-bit greyscale: scale, do not clip to white
                    norm = _to_8bit(norm)
                alpha = 'A' in norm.getbands() or 'transparency' in norm.info
                return norm.convert('RGBA' if alpha else 'RGB'), fmt, orientation
    except StegoError:
        raise
    except RuntimeError as exc:
        raise DependencyError(str(exc)) from exc
    except (OSError, ValueError, OverflowError, UnidentifiedImageError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageError(f'Cannot decode image: {exc}') from exc


def _output(fmt):
    if not isinstance(fmt,str): raise ImageError('Output format must be PNG, BMP or JPEG.')
    fmt = fmt.upper()
    if fmt == 'JPG': fmt = 'JPEG'
    if fmt not in ('PNG','BMP','JPEG'):
        raise ImageError('Choose PNG, BMP or JPEG for output. HEIC/HEIF is input only.')
    return fmt


def _icc(im):
    profile = im.info.get('icc_profile')
    return {'icc_profile':profile} if isinstance(profile,bytes) and profile[16:20] == b'RGB ' else {}


def _is_grey(rgb):
    """True for a black-and-white picture stored as RGB (red = green = blue everywhere)."""
    a = np.asarray(rgb)
    return bool((a[:,:,0]==a[:,:,1]).all() and (a[:,:,1]==a[:,:,2]).all())


def _save(im, fmt, **kwargs):
    buf = BytesIO()
    im.save(buf, fmt, **kwargs)
    if buf.tell() > MAX_FILE: raise ImageError('Generated carrier exceeds the 40 MiB upload limit.')
    return buf.getvalue()


# ---------------------------------------------------------------- JPEG mode (pure Python, no native helper)
# The old version needed a compiled C program (libjpeg) to read and write the JPEG's stored DCT coefficients.
# That program was missing on most computers, so every JPEG failed with "JPEG is not available on this server".
# Here the same idea is done with NumPy only: the picture's luminance is cut into 8x8 blocks, the same four
# DCT coefficients per block are computed directly (an orthonormal 2-D DCT-II, exactly what JPEG uses), moved
# onto a quantisation-index-modulation grid, turned back into pixels, and saved with Pillow. The reader decodes
# whatever file it receives (even after WhatsApp re-compressed it) and measures the same coefficients again.
def _make_kernels():
    n = np.arange(8)
    c = np.where(n == 0, math.sqrt(1/8), math.sqrt(2/8))[:, None] * np.cos((2*n[None, :] + 1) * n[:, None] * math.pi / 16)
    # [frequency][row][column]: row = vertical frequency, column = horizontal frequency (JPEG natural order k = 8*row + col)
    return np.stack([np.outer(c[k // 8], c[k % 8]) for k in _JPEG_FREQS]).astype(np.float32).reshape(4, 64)

_KERNELS = _make_kernels()


def _block_coefficients(plane):
    """The four data coefficients of every full 8x8 block of a 2-D array, as one flat array (block by block)."""
    h, w = plane.shape
    hb, wb = h // 8, w // 8
    out = np.empty((hb, wb, 4), np.float32)
    rows_per_chunk = max(1, 1_500_000 // max(1, wb * 64))
    for r in range(0, hb, rows_per_chunk):
        n = min(rows_per_chunk, hb - r)
        part = plane[r*8:(r+n)*8, :wb*8].reshape(n, 8, wb, 8).transpose(0, 2, 1, 3).reshape(n*wb, 64)
        out[r:r+n] = (part @ _KERNELS.T).reshape(n, wb, 4)
    return out.reshape(-1)


def _add_block_deltas(plane, delta):
    """plane += the pixels that a change of `delta` in the four data coefficients of each block produces (inverse DCT)."""
    h, w = plane.shape
    hb, wb = h // 8, w // 8
    d = delta.reshape(hb, wb, 4)
    rows_per_chunk = max(1, 1_500_000 // max(1, wb * 64))
    for r in range(0, hb, rows_per_chunk):
        n = min(rows_per_chunk, hb - r)
        add = (d[r:r+n].reshape(n*wb, 4) @ _KERNELS).reshape(n, wb, 8, 8).transpose(0, 2, 1, 3).reshape(n*8, wb*8)
        plane[r*8:(r+n)*8, :wb*8] += add


def _luma_of_file(data):
    """Brightness (Y) of every pixel of a received picture file, exactly as the file stores it.

    For a JPEG the decoder is asked for the luminance plane itself (no colour conversion, no rounding of
    colours), so a message survives however the colours were re-compressed. Other formats use the standard
    luma formula, which is the same one JPEG uses.
    """
    try:
        with Image.open(BytesIO(data)) as im:
            if im.width * im.height > MAX_PIXELS or max(im.size) > 12000:
                raise ImageError('Image exceeds 25 megapixels or 12,000 pixels on one side.')
            if im.format in ('JPEG', 'MPO'):
                im.draft('L', im.size)
            return np.asarray(im.convert('L'), dtype=np.float32)
    except StegoError:
        raise
    except (OSError, ValueError, OverflowError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ImageError(f'Cannot decode image: {exc}') from exc


class _Jpeg:
    ident = 2
    name = 'jpeg-dct-qim-ecc'
    # source = bytes of a picture file (reading) or a Pillow image (hiding). Both give the same data to work on:
    # the brightness plane, cut into 8x8 blocks, and the four DCT values of every block (`co`, in a fixed order).
    def __init__(self, source):
        self.colour = None          # (Cb, Cr) of the cover when hiding in a colour picture; None for grey / reading
        self.icc = {}
        if isinstance(source, Image.Image):
            rgb = source.convert('RGB')
            if _is_grey(rgb):
                luma = rgb.convert('L')
            else:
                ycc = rgb.convert('YCbCr')
                luma, self.colour = ycc.getchannel(0), (ycc.getchannel(1), ycc.getchannel(2))
            self.icc = _icc(source)
            plane = np.asarray(luma, dtype=np.float32)
        elif isinstance(source, (bytes, bytearray)):
            _validate_blob(bytes(source))
            plane = _luma_of_file(bytes(source))
        else:
            raise ImageError('Expected image bytes or a Pillow image.')
        h, w = plane.shape
        self.size = (w, h)
        self.plane = plane
        self.blocks = (w // 8, h // 8)
        self.co = _block_coefficients(plane)      # what is in the picture now
        self.goal = self.co.copy()                # what write() wants it to be
        self.hn = HEADER_BYTES*16*HDR_REPEATS
        self.slots = len(self.co)
        self.order = _rank(b'jpeg-public-header-v1'+struct.pack('>II',*self.blocks),self.slots)

    def fit(self, n):
        return self.slots >= self.hn + n*16*BODY_REPEATS

    def max_body(self):
        return max(0,(self.slots-self.hn)//(16*BODY_REPEATS))

    def _route(self, n, seed, header):
        repeats = HDR_REPEATS if header else BODY_REPEATS
        if header:
            idx = self.order[:n*16*repeats]
        else:
            rest = self.order[self.hn:]
            idx = rest[_rank(seed+b'/jpeg/route',len(rest),n*16*repeats)]
        dither = (_rng(seed+b'/jpeg/dither').random_raw(len(idx)) % STEP).astype(np.float32)
        return idx, dither, repeats

    # Moves each chosen coefficient to the nearest point of the grid that stands for its bit: bit 0 sits at
    # dither + 2*STEP*k, bit 1 at dither + STEP + 2*STEP*k. A coefficient is only ever moved, never rebuilt.
    def write(self,data,seed,header=False):
        idx,dither,repeats = self._route(len(data),seed,header)
        bits = np.tile(_ecc_encode(data),repeats).astype(np.float32)
        x = self.co[idx]
        offset = dither + bits*STEP
        target = offset + 2*STEP*np.floor((x-offset+STEP)/(2*STEP))
        too_big = np.abs(target) > 1000                   # keep inside what a JPEG can store
        target[too_big] -= 2*STEP*np.sign(target[too_big])
        self.goal[idx] = target

    # Soft reading: how close each coefficient is to the "1" grid (+) or the "0" grid (-), added up over the repeats.
    def read(self,n,seed,header=False):
        idx,dither,repeats = self._route(n,seed,header)
        if not len(idx): return b''
        x = self.co[idx] - dither
        score = 2*np.abs(np.mod(x+STEP,2*STEP)-STEP)-STEP
        return _ecc_decode(score.reshape(repeats,-1).sum(axis=0))

    def _file(self, plane):
        y = Image.fromarray(plane.astype(np.uint8))
        im = y if self.colour is None else Image.merge('YCbCr', (y, *self.colour))
        buf = BytesIO()
        im.save(buf, 'JPEG', quality=JPEG_QUALITY, subsampling=0, **self.icc)
        return buf.getvalue()

    # Pixels are whole numbers between 0 and 255, and the JPEG file rounds again, so the coefficients that come
    # back are slightly off the grid points. Each round compares what the saved file really contains with what
    # was wanted and pushes the difference back in, so rounding and clipping errors do not pile up.
    def render(self,fmt):
        touched = np.flatnonzero(self.goal != self.co)
        push = self.goal.copy()
        best = None
        for _ in range(5):
            plane = self.plane.copy()
            delta = np.zeros_like(push)
            delta[touched] = push[touched] - self.co[touched]
            _add_block_deltas(plane, delta)
            data = self._file(np.clip(np.rint(plane), 0, 255))
            if not len(touched): return data
            err = self.goal[touched] - _block_coefficients(_luma_of_file(data))[touched]
            worst = float(np.abs(err).max())
            if best is None or worst < best[0]: best = (worst, data)
            if worst <= 2.0: break
            push[touched] += err
        if len(best[1]) > MAX_FILE: raise ImageError('JPEG result exceeds file limit.')
        return best[1]


def _rng(seed):
    return np.random.PCG64(int.from_bytes(hashlib.sha256(seed).digest()[:16],'big'))

def _rank(seed, population, take=None):
    keys = _rng(seed).random_raw(population)
    return np.argsort(keys,kind='stable')[:take].astype(np.int32,copy=False)


def _make_codebook():
    nibbles = np.arange(16,dtype=np.uint8)[:,None]
    a,b,c,d = ((nibbles >> np.array([3,2,1,0],np.uint8))&1).T
    base = np.stack([a^b^d,a^c^d,a,b^c^d,b,c,d],axis=1)
    return np.concatenate([base,(base.sum(axis=1,keepdims=True)%2).astype(np.uint8)],axis=1)

_CODES = _make_codebook()
_SIGNS = _CODES.astype(np.int16)*2-1


def _ecc_encode(data):
    x = np.frombuffer(data,dtype=np.uint8)
    return _CODES[np.stack((x>>4,x&15),axis=1)].reshape(-1)


def _ecc_decode(scores):
    decoded = np.argmax(scores.astype(np.int16).reshape(-1,8) @ _SIGNS.T,axis=1).astype(np.uint8)
    return ((decoded[::2]<<4)|decoded[1::2]).tobytes()

# PNG / BMP Algorithm
# Scores 8x8 tiles by texture & keeps most textured half
# Score ignores last bit -> changing it doesn't change which tiles extraction picks 
# write() hides 3 message bits in 7 RGB channel values changing at most one of them by +1 or -1
def _busy_values(a,grey):
    # indices of the values used for hiding: the most textured half of the 8x8 tiles, without
    # transparent pixels; one value per pixel in a grey picture, three otherwise
    h,w = a.shape[:2]
    gray = (a[:,:,0]>>1).astype(np.int16) + 2*(a[:,:,1]>>1) + (a[:,:,2]>>1)
    tx,ty = (w+7)//8,(h+7)//8
    padded = np.pad(gray,((0,ty*8-h),(0,tx*8-w)),mode='edge')
    tiles = padded.reshape(ty,8,tx,8).transpose(0,2,1,3)
    score = np.abs(np.diff(tiles,axis=2)).sum(axis=(2,3),dtype=np.int32)
    score += np.abs(np.diff(tiles,axis=3)).sum(axis=(2,3),dtype=np.int32)
    keep = np.zeros(tx*ty,dtype=bool)
    keep[np.argsort(-score.ravel(),kind='stable')[:(tx*ty+1)//2]] = True
    mask = np.repeat(np.repeat(keep.reshape(ty,tx),8,axis=0),8,axis=1)[:h,:w]
    if a.shape[2] == 4: mask = mask & (a[:,:,3]>0)
    pixels = np.flatnonzero(mask).astype(np.int32,copy=False)
    return pixels if grey else (pixels[:,None]*3+np.arange(3,dtype=np.int32)).reshape(-1)

class _Spatial:
    ident = 1
    name = 'texture-adaptive-matrix'
    def __init__(self,im):
        self.im = im
        a = np.array(im)
        h,w,c = a.shape
        self.alpha = a[:,:,3].copy() if c == 4 else None
        # A black-and-white picture (red = green = blue everywhere) keeps ONE value per pixel and is
        # saved in grey mode again: changing the three channels separately would add colour and give
        # the message away. The reader makes the same check on the grey file, so both sides agree.
        self.grey = bool((a[:,:,0]==a[:,:,1]).all() and (a[:,:,1]==a[:,:,2]).all())
        self.indices = _busy_values(a,self.grey)
        if self.grey:
            self.rgb = np.ascontiguousarray(a[:,:,0]).reshape(-1)
        else:
            self.rgb = np.ascontiguousarray(a[:,:,:3]).reshape(-1)
        self.groups = len(self.indices)//7
        self.hg = (HEADER_BYTES*8+2)//3
        self.order = _rank(b'spatial-public-header-v1'+struct.pack('>II',w,h),self.groups)
        self.shape = h,w

    def fit(self,n): return self.groups >= self.hg + (n*8+2)//3
    def max_body(self): return max(0,(self.groups-self.hg)*3//8)

    def _indices(self,n,seed,header):
        k=(n*8+2)//3
        if header:
            groups=self.order[:k]
        else:
            rest=self.order[self.hg:]
            groups=rest[_rank(seed+b'/spatial/route',len(rest),k)]
        return self.indices[groups[:,None]*7+np.arange(7,dtype=np.int32)]

    def _syndrome(self, indices):
        return np.bitwise_xor.reduce((self.rgb[indices]&1)*np.arange(1,8,dtype=np.uint8),axis=1)

    def write(self,data,seed,header=False):
        idx=self._indices(len(data),seed,header)
        bits=np.unpackbits(np.frombuffer(data,dtype=np.uint8))
        bits=np.pad(bits,(0,(-len(bits))%3)).reshape(-1,3)
        goal=bits @ np.array([4,2,1],np.uint8)
        change=self._syndrome(idx)^goal
        rows=np.flatnonzero(change)
        where=idx[rows,change[rows]-1]
        # +1 or -1 at random instead of flipping the last bit (LSB matching): the last bit ends up the
        # same, but the 2k <-> 2k+1 pattern that chi-square, RS, SPA and WS detect is not created
        if not hasattr(self,'_cover'): self._cover=self.rgb.copy()
        v=self.rgb[where].astype(np.int16)
        step=np.where(np.frombuffer(os.urandom(len(where)),np.uint8)&1,1,-1).astype(np.int16)
        step[v==0]=1; step[v==255]=-1
        self.rgb[where]=(v+step).astype(np.uint8)

    # A +1/-1 change can alter the top 7 bits that the tile choice reads. In any tile the reader would
    # no longer pick, the changes go back to flips (a flip keeps the top 7 bits), so the reader always
    # finds the same tiles. Usually about 0.2% of the changes; the reader itself is unchanged.
    def _keep_tiles(self):
        if not hasattr(self,'_cover'): return
        while True:
            a=self.rgb.reshape(*self.shape,1 if self.grey else 3)
            if self.grey: a=np.repeat(a,3,axis=2)
            if self.alpha is not None: a=np.dstack([a,self.alpha])
            lost=np.setdiff1d(self.indices,_busy_values(a,self.grey),assume_unique=True)
            moved=lost[(self.rgb[lost]!=self._cover[lost])&(self.rgb[lost]!=(self._cover[lost]^1))]
            if moved.size==0: return
            self.rgb[moved]=self._cover[moved]^1

    def read(self,n,seed,header=False):
        words=self._syndrome(self._indices(n,seed,header))
        bits=((words[:,None]>>np.array([2,1,0],np.uint8))&1).reshape(-1)
        return np.packbits(bits[:n*8]).tobytes()

    def render(self,fmt):
        self._keep_tiles()
        if self.grey:
            grey=Image.fromarray(self.rgb.reshape(*self.shape))
            if self.alpha is not None and fmt=='PNG': grey=Image.merge('LA',(grey,Image.fromarray(self.alpha)))
            return _save(grey,fmt)
        rgb=Image.fromarray(self.rgb.reshape(*self.shape,3))
        if self.alpha is not None and fmt=='PNG': rgb.putalpha(Image.fromarray(self.alpha))
        return _save(rgb,fmt,**(_icc(self.im) if fmt == 'PNG' else {}))

def _fit(im, max_side):
    """Shrink a picture (keeping its shape) so its longer side is at most max_side; smaller pictures are left alone."""
    if not max_side or max(im.size) <= max_side: return im
    k = max_side / max(im.size)
    size = (max(1, round(im.width*k)), max(1, round(im.height*k)))
    return im.resize(size, Image.LANCZOS)

# Picks the algorithm based on the output
# max_side (optional) shrinks the picture first; "WhatsApp-safe" hiding uses MESSENGER_MAX_SIDE so that chat apps
# have nothing to resize and only re-compress, which the JPEG mode survives.
def _prepare(cover, output_format, max_side=None):
    fmt = _output(output_format)
    if max_side is not None and (not isinstance(max_side,int) or isinstance(max_side,bool) or not 64 <= max_side <= 12000):
        raise ImageError('max_side must be a whole number of pixels between 64 and 12000.')
    im,original,orientation = _load(cover)
    if fmt != 'PNG' and im.mode=='RGBA' and im.getchannel('A').getextrema() != (255,255):
        raise ImageError('This image has transparency. Choose PNG to preserve it.')
    resized = max_side is not None and max(im.size) > max_side
    im = _fit(im, max_side)
    if fmt != 'JPEG': return _Spatial(im),fmt,original,im.size,resized
    return _Jpeg(im),fmt,original,im.size,True

def _password(password):
    if password is None: return None
    if not isinstance(password,str) or not password:
        raise PasswordError('Provide a nonempty password, or None for an unencrypted demo.')
    try: data = password.encode('utf-8')
    except UnicodeError as exc: raise PasswordError('Invalid password encoding.') from exc
    if len(data)>1024: raise PasswordError('Password exceeds 1024 UTF-8 bytes.')
    return data

# Uses password and random salt -> key for encryption and route to put payload 
def _keys(password, salt):
    if password is None: return None,b'public-demo/'+salt
    key = hashlib.scrypt(password,salt=salt,n=2**15,r=8,p=1,dklen=64,maxmem=64*1024*1024)
    return key[:32],key[32:]


def _crc(data): return struct.pack('>I',zlib.crc32(data))
_HSEED = b'ILAB/public/bootstrap/v1'

# how many message bytes fit after accounting for overhead.measure()
# compares original and modified RGB values and reports distortion 
def capacity(cover: bytes, output_format: str = 'PNG', *, encrypted: bool = True, max_side: int | None = None) -> Capacity:
    """Report usable user bytes after header, integrity and error-correction overhead.

    With max_side the picture is shrunk first (width/height in the result are the final size)."""
    codec,fmt,original,(w,h),normalized = _prepare(cover,output_format,max_side)
    overhead = 16 if encrypted else 4
    return Capacity(original,fmt,codec.name,w,h,min(MAX_MSG,max(0,codec.max_body()-overhead)),
                    encrypted,codec.fit(overhead),normalized)

# Main hiding function 
# Converting text to UTF-8 bytes, checks that it fits, and builds a header
# Header includes message length and whether encrypted or not  
def embed(cover: bytes, message: bytes | str, *, password: str | None = None,
          output_format: str = 'PNG', max_side: int | None = None) -> EmbedResult:
    """Embed a binary or UTF-8 message and verify extraction from the exact output."""
    secret = _password(password)
    if isinstance(message,str):
        try: message=message.encode('utf-8')
        except UnicodeError as exc: raise PayloadError('Message is not valid UTF-8.') from exc
    if not isinstance(message,bytes): raise PayloadError('Use bytes or a UTF-8 string.')
    if len(message)>MAX_MSG: raise CapacityError('Payload exceeds the 2 MiB safety limit.')
    codec,fmt,_,_,normalized = _prepare(cover,output_format,max_side)
    encrypted = secret is not None
    overhead = 16 if encrypted else 4
    allowed = min(MAX_MSG,max(0,codec.max_body()-overhead))
    if not codec.fit(overhead+len(message)):
        raise CapacityError(f'{len(message)} payload bytes do not fit; usable capacity is {allowed} bytes. Try a larger image or PNG.')
    salt = os.urandom(16)
    nonce = os.urandom(12) if encrypted else bytes(12)
    header = _HEADER.pack(MAGIC,VERSION,codec.ident,encrypted,len(message),salt,nonce)
    header += _crc(header)
    key,route = _keys(secret,salt)
    body = AESGCM(key).encrypt(nonce,message,header) if encrypted else message+_crc(header+message)
    # Hides header & payload
    codec.write(header,_HSEED,header=True)
    codec.write(body,route)
    rendered = codec.render(fmt)
    # tries extracting from the finished image to make sure it got the right message (matches) at that the new image works
    try:
        recovered = _extract(rendered,secret,prederived=(salt,key,route))
    except StegoError as exc:
        raise PayloadError('The generated image did not pass the extraction check; no file was returned.') from exc
    if recovered != message: raise PayloadError('The generated image failed byte-for-byte verification.')
    return EmbedResult(rendered,fmt,{'PNG':'image/png','BMP':'image/bmp','JPEG':'image/jpeg'}[fmt],
                       codec.name,len(message),allowed,normalized)

# reads the header, before needing the password
# checks that header belongs to our app, and learns how much to read 
# w/ same password and salt -> recreates route and encryption key 
# The reader does not trust the file extension: a JPEG is tried with the JPEG method first and a PNG/BMP with the
# spatial one first, but the other method is tried too, so a message still opens after e.g. a screenshot (PNG) of a
# JPEG-mode picture. Only a header with the right tag AND a matching CRC-32 is accepted.
def _parse_header(codec):
    if not codec.fit(0): raise NoPayloadError('Image is too small to contain a compatible message.')
    header = codec.read(HEADER_BYTES,_HSEED,header=True)
    raw, check = header[:-4], header[-4:]
    magic,version,ident,flag,length,salt,nonce = _HEADER.unpack(raw)
    if magic!=MAGIC or _crc(raw)!=check:
        raise NoPayloadError('No readable Image Stego Lab payload; the file may be unsupported or altered.')
    if version!=VERSION or ident!=codec.ident or flag not in (0,1):
        raise PayloadError('Unsupported payload version or mode.')
    body_n = length+(16 if flag else 4)
    if length>MAX_MSG or not codec.fit(body_n): raise PayloadError('Inconsistent payload length.')
    return codec, header, flag, body_n, salt, nonce


def _read_header(stego):
    im,fmt,_ = _load(stego)
    if fmt not in ('PNG','BMP','JPEG'):
        raise ImageError('Extract from the generated PNG, BMP or JPEG, not the source HEIC.')
    methods = (lambda: _Jpeg(stego), lambda: _Spatial(im))
    if fmt != 'JPEG': methods = methods[::-1]
    first = None
    for make in methods:
        try:
            return _parse_header(make())
        except PayloadError as exc:
            first = first or exc
    raise first


def automatic_key_identifier(stego: bytes) -> bytes:
    """Public, validated locked header; stable across supported re-saves.

    Not a secret or proof of authenticity. AES-GCM still authenticates the
    payload after the account-authorized key lookup.
    """
    _, header, flag, _, _, _ = _read_header(stego)
    if not flag:
        raise PayloadError('Image is not password protected.')
    return header


def _extract(stego, secret, prederived=None):
    codec, header, flag, body_n, salt, nonce = _read_header(stego)
    if flag and secret is None: raise PasswordError('This message needs its password.')
    secret = secret if flag else None
    if prederived is not None and prederived[0]==salt:
        _,key,route = prederived
    else:
        key,route = _keys(secret,salt)
    body = codec.read(body_n,route)
    if flag:
        try: return AESGCM(key).decrypt(nonce,body,header)
        except InvalidTag as exc: raise PasswordError('Wrong password or image damaged; authentication failed.') from exc
    if _crc(header+body[:-4])!=body[-4:]: raise PayloadError('Hidden message is damaged.')
    return body[:-4]
# if authentication fails -> gives error 

def extract(stego: bytes, *, password: str | None = None) -> bytes:
    """Extract without the original image; never return a failed authentication."""
    return _extract(stego,_password(password))


def measure(cover: bytes, stego: bytes) -> Quality:
    """Compare decoded RGB values; this does not measure detectability.

    If the result was shrunk on purpose (WhatsApp-safe mode) the cover is shrunk the same way first."""
    a,_,_ = _load(cover)
    b,_,_ = _load(stego)
    resized = a.size!=b.size
    if resized:
        if abs(a.width/a.height - b.width/b.height) > 0.02 or b.width > a.width:
            raise ImageError('Quality measurement requires matching dimensions.')
        a = a.resize(b.size, Image.LANCZOS)
    h,w = a.height,a.width
    x,y = np.asarray(a)[:,:,:3],np.asarray(b)[:,:,:3]
    sse,changed = 0,0
    for start in range(0,h,128):
        diff = x[start:start+128].astype(np.int16)-y[start:start+128]
        count = np.count_nonzero(diff)
        changed+=int(count)
        sse+=int(np.square(diff,dtype=np.int32).sum(dtype=np.int64))
    mse=sse/(h*w*3)
    return Quality(mse,None if mse==0 else 10*math.log10(255**2/mse),changed/(h*w*3),w,h,resized)


def _bounded_file(path, limit):
    with Path(path).expanduser().open('rb') as stream:
        data=stream.read(limit+1)
    if len(data)>limit: raise StegoError(f'Input exceeds the {limit}-byte limit.')
    return data

# Terminal Interface 
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    cmd=sub.add_parser('embed',help='Hide text or a file; password requested unless --demo.')
    cmd.add_argument('cover'); cmd.add_argument('output')
    src=cmd.add_mutually_exclusive_group(required=True)
    src.add_argument('--text'); src.add_argument('--file')
    cmd.add_argument('--demo',action='store_true',help='No password; no confidentiality.')
    cmd.add_argument('--max-side',type=int,default=None,help='Shrink the picture so its longer side is at most this many pixels. '
                     f'Use {MESSENGER_MAX_SIDE} with a .jpg output for pictures that will be sent as WhatsApp photos.')
    cmd=sub.add_parser('extract',help='Recover message bytes; prompts if needed.')
    cmd.add_argument('stego'); cmd.add_argument('output')
    cmd=sub.add_parser('capacity'); cmd.add_argument('cover'); cmd.add_argument('--format',default='PNG')
    cmd.add_argument('--demo',action='store_true'); cmd.add_argument('--max-side',type=int,default=None)
    cmd=sub.add_parser('quality'); cmd.add_argument('cover'); cmd.add_argument('stego')
    args=parser.parse_args(argv)
    try:
        if args.command=='embed':
            fmt={'.png':'PNG','.bmp':'BMP','.jpg':'JPEG','.jpeg':'JPEG'}.get(Path(args.output).suffix.lower())
            if fmt is None: raise ImageError('Output filename must end in .png, .bmp, .jpg or .jpeg.')
            message=args.text if args.file is None else _bounded_file(args.file,MAX_MSG)
            password=None if args.demo else getpass('New password: ')
            result=embed(_bounded_file(args.cover,MAX_FILE),message,password=password,output_format=fmt,max_side=args.max_side)
            # Saving the new photo
            with Path(args.output).expanduser().open('xb') as f: f.write(result.image)
            print(f'{result.message_bytes} bytes embedded and verified; mode: {result.mode}.')
        elif args.command=='extract':
            data=_bounded_file(args.stego,MAX_FILE)
            try: message=extract(data)
            except PasswordError: message=extract(data,password=getpass('Password: '))
            # Saving the recovered text 
            with Path(args.output).expanduser().open('xb') as f: f.write(message) # xb = create new binary file, don't overwrite
            print(f'{len(message)} bytes recovered.')
        elif args.command=='capacity':
            print(json.dumps(asdict(capacity(_bounded_file(args.cover,MAX_FILE),args.format,encrypted=not args.demo,max_side=args.max_side)),indent=2))
        else:
            print(json.dumps(asdict(measure(_bounded_file(args.cover,MAX_FILE),_bounded_file(args.stego,MAX_FILE))),indent=2))
    except (StegoError,OSError,EOFError) as exc:
        parser.exit(2,f'Error: {exc}\n')

if __name__=='__main__': main()
