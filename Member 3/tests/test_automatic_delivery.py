"""Automated tests for automatic receiver-only symmetric key delivery.

Run from the 'Member 3' folder:
    py -m unittest discover -s tests -v

Runs against an isolated temporary SQLite database; NEVER changes actual accounts.
"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_TMP = tempfile.TemporaryDirectory(prefix='stego-autotest-')
os.environ['STEGO_DATA_DIR'] = _TMP.name
os.environ['STEGO_VERIFY_EMAIL'] = '0'
import app as website  # noqa: E402 (test-specific temp DB set first)


class AutomaticDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        website.app.config.update(TESTING=True)
        cls.alice = website.app.test_client()
        cls.bob = website.app.test_client()
        cls.eve = website.app.test_client()
        for client, first, email in (
            (cls.alice, 'Alice', 'alice.auto-test@example.com'),
            (cls.bob, 'Bob', 'bob.auto-test@example.com'),
            (cls.eve, 'Eve', 'eve.auto-test@example.com'),
        ):
            resp = client.post('/api/auth/register', json={
                'handle': email, 'first_name': first, 'last_name': 'Demo',
                'password': 'ExamplePassword123!'
            })
            assert resp.status_code == 200 and resp.json['ok'], resp.json

    def test_text_autodelivery_and_access_control(self):
        res = self.alice.post('/api/hide', data={
            'carrier':'text', 'automatic':'1', 'lock':'1',
            'recipient':'bob.auto-test@example.com',
            'message':'Meet me at 5', 'cover':'Hello everyone, how are you today?'
        })
        self.assertEqual(res.status_code,200,res.json)
        mid=res.json['auto_message_id']
        self.assertNotIn('Meet me at 5',res.json['text'])
        self.assertEqual(self.eve.get('/api/auto/'+mid).status_code,403)
        self.assertEqual(self.alice.get('/api/auto/'+mid).status_code,403)
        self.assertEqual(self.eve.post('/api/reveal',data={
            'carrier':'text','auto_message_id':mid}).status_code,403)
        listing=self.bob.get('/api/auto/inbox').json
        self.assertTrue(any(item['id']==mid for item in listing['messages']))
        loaded=self.bob.get('/api/auto/'+mid).json
        self.assertEqual(loaded['text'],res.json['text'])
        reveal=self.bob.post('/api/reveal',data={'carrier':'text','auto_message_id':mid})
        self.assertEqual(reveal.status_code,200,reveal.json)
        self.assertEqual(reveal.json['message'],'Meet me at 5')
        self.assertEqual(self.eve.delete('/api/auto/'+mid).status_code,403)
        self.assertEqual(self.bob.delete('/api/auto/'+mid).status_code,200)
        self.assertEqual(self.bob.get('/api/auto/'+mid).status_code,403)

    def test_image_autodelivery_and_manual_mode(self):
        image=Image.new('RGB',(300,300),(124,144,164))
        b=io.BytesIO();image.save(b,format='PNG')
        b.seek(0)
        res=self.alice.post('/api/hide',data={
            'carrier':'image','automatic':'1','lock':'1','recipient':'bob.auto-test@example.com',
            'message':'Image secret','format':'PNG','image':(b,'cover.png')
        },content_type='multipart/form-data')
        self.assertEqual(res.status_code,200, res.get_json(silent=True))
        mid=res.headers.get('X-Stego-Auto-Id')
        self.assertIsNotNone(mid)
        self.assertEqual(self.eve.get('/api/auto/'+mid).status_code,403)
        loaded=self.bob.get('/api/auto/'+mid)
        self.assertEqual(loaded.status_code,200)
        self.assertTrue(loaded.data.startswith(b'\x89PNG'))
        revealed=self.bob.post('/api/reveal',data={'carrier':'image','auto_message_id':mid})
        self.assertEqual(revealed.status_code,200,revealed.json)
        self.assertEqual(revealed.json['message'],'Image secret')

        manual=self.alice.post('/api/hide',data={
            'carrier':'text','lock':'1','password':'ManualPassword2026!',
            'cover':'Just a normal sentence.', 'message':'Manual mode survives'
        })
        self.assertEqual(manual.status_code,200,manual.json)
        revealed=self.bob.post('/api/reveal',data={
            'carrier':'text','text':manual.json['text'],'password':'ManualPassword2026!'
        })
        self.assertEqual(revealed.status_code,200,revealed.json)
        self.assertEqual(revealed.json['message'],'Manual mode survives')

    def test_external_text_only_and_recipient_isolation(self):
        secret = 'Meet tomorrow — مرحبا 🔑'
        res = self.alice.post('/api/hide', data={
            'carrier': 'text', 'automatic': '1', 'external_only': '1', 'lock': '1',
            'recipient': 'bob.auto-test@example.com', 'message': secret,
            'cover': 'Hello everyone, how are you today?'
        })
        self.assertEqual(res.status_code, 200, res.json)
        carrier, mid = res.json['text'], res.json['auto_message_id']
        self.assertNotIn(secret, carrier)
        self.assertNotIn(mid, [m['id'] for m in self.bob.get('/api/auto/inbox').json['messages']])
        self.assertEqual(self.bob.get('/api/auto/'+mid).status_code, 403)
        row = website.db.one('SELECT * FROM automatic_messages WHERE id=?', mid)
        self.assertEqual(row['stego_payload'], b'')
        self.assertEqual(row['external_only'], 1)
        self.assertEqual(len(row['carrier_digest']), 32)
        for client in (self.alice, self.eve):
            denied = client.post('/api/reveal', data={'carrier': 'text', 'text': carrier})
            self.assertEqual(denied.status_code, 401, denied.json)
            self.assertNotIn('message', denied.json)
        allowed = self.bob.post('/api/reveal', data={'carrier': 'text', 'text': carrier})
        self.assertEqual(allowed.status_code, 200, allowed.json)
        self.assertEqual(allowed.json['message'], secret)
        self.assertTrue(allowed.json['automatic'])

    def test_external_image_and_lossless_resave(self):
        image = Image.new('RGB', (300, 300), (124, 144, 164))
        source = io.BytesIO(); image.save(source, format='PNG'); source.seek(0)
        res = self.alice.post('/api/hide', data={
            'carrier': 'image', 'automatic': '1', 'external_only': '1', 'lock': '1',
            'recipient': 'bob.auto-test@example.com', 'message': 'External image secret',
            'format': 'PNG', 'image': (source, 'cover.png')})
        self.assertEqual(res.status_code, 200, res.get_json(silent=True))
        self.assertEqual(self.bob.get('/api/auto/'+res.headers['X-Stego-Auto-Id']).status_code, 403)
        changed = io.BytesIO()
        Image.open(io.BytesIO(res.data)).save(changed, format='BMP')
        data = changed.getvalue()
        denied = self.eve.post('/api/reveal', data={'carrier': 'image', 'image': (io.BytesIO(data), 'received.bmp')})
        self.assertEqual(denied.status_code, 401, denied.json)
        allowed = self.bob.post('/api/reveal', data={'carrier': 'image', 'image': (io.BytesIO(data), 'received.bmp')})
        self.assertEqual(allowed.status_code, 200, allowed.json)
        self.assertEqual(allowed.json['message'], 'External image secret')

    @staticmethod
    def _png(size, colour):
        b = io.BytesIO(); Image.new('RGB', size, colour).save(b, format='PNG'); b.seek(0)
        return b

    @staticmethod
    def _parts(res):
        import base64
        return [base64.b64decode(p['data'].split(',', 1)[1]) for p in res.json['parts']]

    def _reveal(self, client, pictures):
        """Upload the pictures in the given order (first as 'image', the rest as 'more'), no password."""
        data = {'carrier': 'image', 'image': (io.BytesIO(pictures[0]), 'a.png')}
        if len(pictures) > 1:
            data['more'] = [(io.BytesIO(p), f'p{i}.png') for i, p in enumerate(pictures[1:])]
        return client.post('/api/reveal', data=data)

    def test_split_message_with_automatic_protection(self):
        res = self.alice.post('/api/hide', data={
            'carrier': 'image', 'automatic': '1', 'external_only': '1', 'lock': '1',
            'recipient': 'bob.auto-test@example.com', 'message': 'Two halves, no password', 'format': 'PNG',
            'split': '1', 'image': (self._png((300, 300), (124, 144, 164)), 'one.png'),
            'image2': (self._png((300, 300), (90, 120, 60)), 'two.png')})
        self.assertEqual(res.status_code, 200, res.json)
        self.assertTrue(res.json['split'] and res.json['auto_message_id'])
        self.assertEqual(res.json['auto_recipient'], 'bob.auto-test@example.com')
        one, two = self._parts(res)
        for order in ([one, two], [two, one]):          # any order, starting from either half
            revealed = self._reveal(self.bob, order)
            self.assertEqual(revealed.status_code, 200, revealed.json)
            self.assertEqual(revealed.json['message'], 'Two halves, no password')
        self.assertNotEqual(self._reveal(self.eve, [one, two]).status_code, 200)
        self.assertNotEqual(self._reveal(self.alice, [one, two]).status_code, 200)

    def test_spread_message_with_automatic_protection(self):
        room = website.img.capacity(self._png((96, 96), (1, 2, 3)).getvalue(), 'PNG', encrypted=True).max_message_bytes
        message = ('spread over several pictures ' * 40)[:room + room // 2]     # needs more than one picture
        res = self.alice.post('/api/hide', data={
            'carrier': 'image', 'automatic': '1', 'external_only': '1', 'lock': '1',
            'recipient': 'bob.auto-test@example.com', 'message': message, 'format': 'PNG',
            'image': (self._png((96, 96), (124, 144, 164)), 'a.png'), 'more_count': '2',
            'image_m0': (self._png((96, 96), (60, 90, 30)), 'b.png'),
            'image_m1': (self._png((96, 96), (200, 100, 50)), 'c.png')})
        self.assertEqual(res.status_code, 200, res.json)
        self.assertTrue(res.json['chain'] and res.json['auto_message_id'])
        parts = self._parts(res)
        self.assertGreater(len(parts), 1)
        revealed = self._reveal(self.bob, parts[::-1])
        self.assertEqual(revealed.status_code, 200, revealed.json)
        self.assertEqual(revealed.json['message'], message)
        self.assertNotEqual(self._reveal(self.eve, parts).status_code, 200)

    def test_gallery_capacity_matches_upload_capacity(self):
        gallery = self.bob.get('/api/gallery').json
        self.assertTrue(gallery['ok'])
        self.assertGreaterEqual(len(gallery['items']), 10)
        for item in gallery['items']:
            if item['own']:
                continue
            self.assertIsNotNone(item['png_capacity'])
            for locked in (True, False):
                cap = self.bob.post('/api/image/capacity', data={
                    'gallery': item['id'], 'format': 'PNG', 'encrypted': '1' if locked else '0'})
                self.assertEqual(cap.status_code, 200, cap.json)
                self.assertEqual(cap.json['max_message_bytes'], item['png_capacity']['locked' if locked else 'unlocked'])

    def test_unencrypted_text_remains_available(self):
        res = self.alice.post('/api/hide', data={'carrier': 'text', 'lock': '0', 'cover': 'An ordinary sentence.', 'message': 'Open message'})
        self.assertEqual(res.status_code, 200, res.json)
        for client in (self.bob, self.eve):
            out = client.post('/api/reveal', data={'carrier': 'text', 'text': res.json['text']})
            self.assertEqual(out.status_code, 200, out.json)
            self.assertEqual(out.json['message'], 'Open message')


if __name__=='__main__':
    unittest.main()
