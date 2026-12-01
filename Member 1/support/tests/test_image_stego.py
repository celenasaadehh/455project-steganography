import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
import image_stego as s


def make_image(w=512,h=384):
    y,x=np.indices((h,w))
    values=np.stack([(x+2*y)%240+8,(x//2+2*y)%235+10,(x+3*y)%233+11],axis=-1)
    return Image.fromarray(values.astype(np.uint8))


def save(im,fmt,**kw):
    b=BytesIO(); im.save(b,fmt,**kw); return b.getvalue()


class ImageStegoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.im=make_image()
        cls.png=save(cls.im,'PNG')
        cls.jpg=save(cls.im,'JPEG',quality=95,subsampling=0)

    def test_png_unicode_encrypted(self):
        text='مرحباً — image lab 🔍'
        stego=s.embed(self.png,text,password='course demo passphrase')
        self.assertEqual(s.extract(stego.image,password='course demo passphrase'),text.encode())
        self.assertEqual(stego.media_type,'image/png')
        with self.assertRaises(s.PasswordError): s.extract(stego.image)
        with self.assertRaises(s.PasswordError): s.extract(stego.image,password='incorrect')

    def test_bmp_roundtrip_and_png_bmp_lossless_conversion(self):
        data=b'\x00\xffbinary\x80\x00'
        original=save(self.im,'BMP')
        b=s.embed(original,data,output_format='BMP')
        self.assertEqual(s.extract(b.image),data)
        self.assertEqual(s.extract(save(Image.open(BytesIO(b.image)),'PNG')),data)

    def test_automatic_identifier_survives_lossless_resave(self):
        secret = 'test-recipient-only-secret'
        locked = s.embed(self.png, b'private', password=secret).image
        converted = save(Image.open(BytesIO(locked)), 'BMP')
        self.assertEqual(s.automatic_key_identifier(locked), s.automatic_key_identifier(converted))
        self.assertEqual(s.extract(converted, password=secret), b'private')
        with self.assertRaises(s.PasswordError): s.extract(converted)
        with self.assertRaises(s.PayloadError): s.automatic_key_identifier(s.embed(self.png, b'open').image)
        other = s.embed(self.png, b'private', password=secret).image
        self.assertNotEqual(s.automatic_key_identifier(locked), s.automatic_key_identifier(other))

    def test_automatic_identifier_survives_jpeg_recompression(self):
        secret = 'test-jpeg-recipient-secret'
        locked = s.embed(self.jpg, b'private', password=secret, output_format='JPEG').image
        recompressed = save(Image.open(BytesIO(locked)), 'JPEG', quality=75, subsampling=2)
        self.assertEqual(s.automatic_key_identifier(locked), s.automatic_key_identifier(recompressed))
        self.assertEqual(s.extract(recompressed, password=secret), b'private')

    def test_png_alpha_and_no_hidden_rgb_changes_behind_zero_alpha(self):
        rgba=np.array(self.im.convert('RGBA')); rgba[:100,:,3]=0; rgba[100:150,:,3]=128
        src=save(Image.fromarray(rgba),'PNG')
        r=s.embed(src,b'alpha preserved')
        out=np.array(Image.open(BytesIO(r.image)))
        self.assertTrue(np.array_equal(out[:,:,3],rgba[:,:,3]))
        self.assertTrue(np.array_equal(out[:100],rgba[:100]))
        self.assertEqual(s.extract(r.image),b'alpha preserved')
        for fmt in ('BMP','JPEG'):
            with self.assertRaises(s.ImageError): s.embed(src,b'test',output_format=fmt)

    def test_exact_spatial_capacity(self):
        c=s.capacity(self.png,encrypted=True)
        self.assertTrue(c.can_embed)
        data=b'A'*c.max_message_bytes
        r=s.embed(self.png,data,password='max-pass')
        self.assertEqual(s.extract(r.image,password='max-pass'),data)
        with self.assertRaises(s.CapacityError): s.embed(self.png,data+b'a',password='max-pass')

    def test_empty_message(self):
        self.assertEqual(s.extract(s.embed(self.png,b'').image),b'')

    def test_clean_and_tiny_inputs_are_not_payloads(self):
        with self.assertRaises(s.PayloadError): s.extract(self.png)
        tiny=save(Image.new('RGB',(3,3)),'PNG')
        self.assertFalse(s.capacity(tiny).can_embed)
        with self.assertRaises(s.CapacityError): s.embed(tiny,b'')
        with self.assertRaises(s.PayloadError): s.extract(tiny)

    def test_bad_images_and_unsupported_formats(self):
        for raw in (b'invalid',save(self.im,'GIF'),b''):
            with self.subTest(raw=raw[:10]), self.assertRaises(s.ImageError): s.embed(raw,b'a')
        with self.assertRaises(s.ImageError): s.embed(self.png,b'a',output_format='HEIC')
        with self.assertRaises(s.PasswordError): s.embed(self.png,b'a',password='')

    def test_plain_body_corruption_is_rejected(self):
        out=s.embed(self.png,b'integrity')
        im,_,_=s._load(out.image)
        codec=s._Spatial(im)
        header=codec.read(s.HEADER_BYTES,s._HSEED,header=True)
        *_,salt,_=s._HEADER.unpack(header[:-4])
        _,seed=s._keys(None,salt)
        idx=codec._indices(len(b'integrity')+4,seed,False)
        codec.rgb[idx[0,0]] ^= 1
        with self.assertRaises(s.PayloadError): s.extract(codec.render('PNG'))

    def test_jpeg_dct_encryption_and_recompression(self):
        data=b'\x00\xff'*48
        r=s.embed(self.jpg,data,password='jpeg-pass',output_format='JPEG')
        self.assertEqual(r.mode,'jpeg-dct-qim-ecc')
        self.assertTrue(r.image.startswith(b'\xff\xd8'))
        self.assertEqual(s.extract(r.image,password='jpeg-pass'),data)
        before,after=s._Jpeg(self.jpg),s._Jpeg(r.image)
        self.assertEqual(before.size,after.size)
        self.assertTrue(np.any(before.co!=after.co))
        for q in (95,85,75,60):
            with self.subTest(quality=q):
                recompressed=save(Image.open(BytesIO(r.image)),'JPEG',quality=q,subsampling=2)
                self.assertEqual(s.extract(recompressed,password='jpeg-pass'),data)
        with self.assertRaises(s.PasswordError): s.extract(r.image,password='wrong')

    def test_jpeg_normalization_and_odd_dimensions(self):
        odd=save(make_image(517,389),'PNG')
        r=s.embed(odd,b'from PNG',output_format='JPEG')
        self.assertTrue(r.jpeg_normalized)
        self.assertEqual(Image.open(BytesIO(r.image)).size,(517,389))
        self.assertEqual(s.extract(r.image),b'from PNG')
        low=save(self.im,'JPEG',quality=25)
        m=s.embed(low,b'from low JPEG',output_format='JPEG')
        self.assertTrue(m.jpeg_normalized)
        self.assertEqual(s.extract(m.image),b'from low JPEG')

    def test_progressive_grayscale_jpeg(self):
        gray=save(self.im.convert('L'),'JPEG',quality=95,progressive=True)
        r=s.embed(gray,b'grayscale',output_format='JPEG')
        self.assertEqual(s.extract(r.image),b'grayscale')
        self.assertEqual(Image.open(BytesIO(r.image)).mode,'L')

    def test_jpeg_capacity_is_exact(self):
        cap=s.capacity(self.jpg,output_format='JPEG',encrypted=False)
        data=b'#'*cap.max_message_bytes
        self.assertEqual(s.extract(s.embed(self.jpg,data,output_format='JPEG').image),data)
        with self.assertRaises(s.CapacityError): s.embed(self.jpg,data+b'#',output_format='JPEG')

    def test_metadata_independence_and_orientation(self):
        exif=Image.Exif(); exif[274]=6; exif[315]='Do not retain artist metadata'
        cover=save(self.im,'JPEG',quality=95,exif=exif)
        r=s.embed(cover,b'normalised orientation',output_format='JPEG')
        with Image.open(BytesIO(r.image)) as decoded:
            self.assertEqual(decoded.size,self.im.size[::-1]); self.assertNotIn(315,decoded.getexif())
        self.assertEqual(s.extract(r.image),b'normalised orientation')
        self.assertEqual(s.measure(cover,r.image).width,self.im.height)

    def test_one_bit_per_ecc_word(self):
        msg=bytes(range(256)); e=s._ecc_encode(msg).astype(np.int16)*2-1
        e.reshape(-1,8)[:,2]*=-1
        self.assertEqual(s._ecc_decode(e),msg)

    def test_jpeg_needs_no_native_helper(self):
        # The old JPEG mode needed a compiled C program. It must work with none, even if one is configured but missing.
        with patch.dict('os.environ',{'STEGO_JPEG_TOOL':'missing/jpegtool'}):
            r=s.embed(self.png,b'no helper needed',output_format='JPEG')
            self.assertEqual(s.extract(r.image),b'no helper needed')

    def test_real_heic_can_be_used_as_cover_for_png_and_jpeg(self):
        heic = (Path(__file__).parent/'fixtures'/'synthetic.heic').read_bytes()
        try:
            a = s.capacity(heic,encrypted=False)
        except s.DependencyError as exc:
            self.skipTest(str(exc))
        self.assertEqual(a.input_format,'HEIF')
        for fmt in ('PNG','JPEG'):
            with self.subTest(format=fmt):
                r=s.embed(heic,b'HEIC input',output_format=fmt)
                self.assertEqual(s.extract(r.image),b'HEIC input')

    # ---------------------------------------------------------------- new: WhatsApp-style sharing
    @staticmethod
    def chat_app(data,quality=70,subsampling=2,limit=1600):
        """What a chat app does to a photo: decode, shrink if bigger than `limit`, re-compress as JPEG (no metadata)."""
        im=Image.open(BytesIO(data)).convert('RGB')
        if max(im.size)>limit:
            k=limit/max(im.size); im=im.resize((round(im.width*k),round(im.height*k)),Image.BICUBIC)
        return save(im,'JPEG',quality=quality,subsampling=subsampling,optimize=True)

    def test_dct_kernels_are_the_jpeg_dct(self):
        # independent, slow, textbook formula for one 8x8 block
        rng=np.random.default_rng(5); block=rng.integers(0,256,(8,8)).astype(np.float64)
        def coeff(v,u):
            a=lambda k: np.sqrt(1/8) if k==0 else np.sqrt(2/8)
            return a(v)*a(u)*sum(block[y,x]*np.cos((2*x+1)*u*np.pi/16)*np.cos((2*y+1)*v*np.pi/16) for y in range(8) for x in range(8))
        got=s._block_coefficients(block.astype(np.float32))
        want=[coeff(k//8,k%8) for k in s._JPEG_FREQS]
        np.testing.assert_allclose(got,want,atol=1e-2)

    def test_jpeg_message_survives_chat_app_recompression(self):
        data=b'Meet me at 5 - bring the notes. '*3
        r=s.embed(self.png,data,password='whatsapp-test',output_format='JPEG',max_side=s.MESSENGER_MAX_SIDE)
        for quality in (85,70,50,40,30):
            for subsampling in (0,2):
                with self.subTest(quality=quality,subsampling=subsampling):
                    self.assertEqual(s.extract(self.chat_app(r.image,quality,subsampling),password='whatsapp-test'),data)
        twice=self.chat_app(self.chat_app(r.image,65),60)      # sent, saved, forwarded
        self.assertEqual(s.extract(twice,password='whatsapp-test'),data)

    def test_jpeg_full_capacity_survives_chat_app(self):
        cap=s.capacity(self.png,'JPEG',encrypted=True)
        data=bytes(range(256))*(cap.max_message_bytes//256+1)
        data=data[:cap.max_message_bytes]
        r=s.embed(self.png,data,password='whatsapp-test',output_format='JPEG')
        self.assertEqual(s.extract(self.chat_app(r.image,60),password='whatsapp-test'),data)

    def test_png_message_does_not_survive_a_chat_app_photo(self):
        # Documented limit: PNG/BMP hide in the last bits, and a chat app turns photos into JPEG. The reader must say
        # "no message", never return something wrong.
        r=s.embed(self.png,b'png secret',password='whatsapp-test',output_format='PNG')
        with self.assertRaises(s.PayloadError): s.extract(self.chat_app(r.image,70),password='whatsapp-test')

    def test_max_side_shrinks_big_pictures_before_hiding(self):
        big=save(make_image(2000,1500),'PNG')
        cap=s.capacity(big,'JPEG',max_side=1024)
        self.assertEqual((cap.width,cap.height),(1024,768))
        r=s.embed(big,b'shrunk first',output_format='JPEG',max_side=1024)
        self.assertEqual(Image.open(BytesIO(r.image)).size,(1024,768))
        self.assertEqual(s.extract(self.chat_app(r.image,60)),b'shrunk first')
        q=s.measure(big,r.image)                  # the cover is shrunk the same way before comparing
        self.assertTrue(q.resized_cover)
        self.assertGreater(q.psnr_db,20)
        small=s.embed(self.png,b'small stays',output_format='JPEG',max_side=1024)
        self.assertEqual(Image.open(BytesIO(small.image)).size,self.im.size)   # never enlarged
        for bad in (10,0,-5,'1024',True,99999):
            with self.subTest(max_side=bad), self.assertRaises(s.ImageError): s.capacity(self.png,'JPEG',max_side=bad)

    def test_jpeg_mode_picture_still_opens_as_a_lossless_copy(self):
        r=s.embed(self.png,b'lossless copy',password='copy-test',output_format='JPEG')
        as_png=save(Image.open(BytesIO(r.image)).convert('RGB'),'PNG')       # e.g. a screenshot
        self.assertEqual(s.extract(as_png,password='copy-test'),b'lossless copy')

    def test_mpo_phone_jpeg_is_accepted(self):
        # Many phones save JPEGs as Pillow's "MPO" (JPEG with extra frames); these used to be rejected.
        b=BytesIO(); self.im.save(b,'MPO',save_all=True,append_images=[self.im.resize((64,48))],quality=92)
        mpo=b.getvalue()
        self.assertEqual(Image.open(BytesIO(mpo)).format,'MPO')
        for fmt in ('PNG','JPEG'):
            with self.subTest(output=fmt):
                r=s.embed(mpo,b'mpo cover',output_format=fmt)
                self.assertEqual(s.extract(r.image),b'mpo cover')

    def test_grey_picture_gives_grey_jpeg(self):
        r=s.embed(save(self.im.convert('L'),'PNG'),b'grey',output_format='JPEG')
        self.assertEqual(Image.open(BytesIO(r.image)).mode,'L')
        self.assertEqual(s.extract(self.chat_app(r.image,60)),b'grey')

    def test_saturated_and_flat_pictures(self):
        for name,arr in (('white',np.full((300,400,3),255,np.uint8)),('black',np.zeros((300,400,3),np.uint8)),
                         ('grey',np.full((300,400,3),128,np.uint8))):
            with self.subTest(name):
                r=s.embed(save(Image.fromarray(arr),'PNG'),b'flat cover',password='flat-pass',output_format='JPEG')
                self.assertEqual(s.extract(self.chat_app(r.image,60),password='flat-pass'),b'flat cover')

    def test_wrong_password_after_recompression_is_refused(self):
        r=s.embed(self.png,b'locked',password='right-pass',output_format='JPEG')
        with self.assertRaises(s.PasswordError): s.extract(self.chat_app(r.image,60),password='wrong-pass')
        with self.assertRaises(s.PasswordError): s.extract(self.chat_app(r.image,60))

    def test_16_bit_greyscale_png_is_scaled_not_clipped(self):
        g=(np.indices((200,300)).sum(0)*40).astype(np.uint16)       # values up to 19,920 of 65,535
        data=save(Image.fromarray(g),'PNG')
        loaded,_,_=s._load(data)
        self.assertEqual(int(np.asarray(loaded).max()),round(int(g.max())/257))
        r=s.embed(data,b'16 bit',output_format='PNG')
        self.assertEqual(s.extract(r.image),b'16 bit')

    def test_spatial_changes_are_one_last_bit_at_most_one_per_seven_values(self):
        r=s.embed(self.png,b'x'*3000,password='lsb-check')
        a=np.asarray(self.im).astype(np.int16); b=np.asarray(Image.open(BytesIO(r.image)).convert('RGB')).astype(np.int16)
        diff=np.abs(a-b)
        self.assertEqual(int(diff.max()),1)                          # only ever +-1
        self.assertTrue(np.all(((a^b)&1)[diff>0]==1))               # every changed value has its last bit changed (+1 or -1)
        # matrix embedding: 3000+16 bytes = 8,043 groups of 7 values; a plain LSB scheme would change ~1.5 values per 3 bits
        changed=int(np.count_nonzero(diff)); groups=(3016*8+2)//3
        self.assertLessEqual(changed,groups+s.HEADER_BYTES*8//3+1)   # at most one change per group (header included)

    def test_quality_values(self):
        q=s.measure(self.png,self.png)
        self.assertIsNone(q.psnr_db)
        self.assertEqual(q.mse,0)
        self.assertGreater(s.measure(self.png,s.embed(self.png,b'x').image).psnr_db,60)


if __name__=='__main__': unittest.main()
