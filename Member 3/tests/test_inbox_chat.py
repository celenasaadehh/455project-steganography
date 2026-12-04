"""Tests for the Reveal inbox (received/sent copies) and chat between accounts.

Run from the 'Member 3' folder:
    py -m unittest discover -s tests -v

Uses an isolated temporary database; never touches real accounts.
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
_TMP = tempfile.TemporaryDirectory(prefix='stego-inboxtest-')
os.environ['STEGO_DATA_DIR'] = _TMP.name
os.environ['STEGO_VERIFY_EMAIL'] = '0'
import app as website  # noqa: E402


def png(color=(120, 140, 200), size=(300, 300)):
    buf = io.BytesIO()
    Image.effect_noise(size, 40).convert('RGB').save(buf, 'PNG')
    return buf.getvalue()


class InboxChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        website.app.config.update(TESTING=True)
        cls.c = {}
        for key, first in (('celine', 'Celine'), ('aya', 'Aya'), ('eve', 'Eve')):
            client = website.app.test_client()
            r = client.post('/api/auth/register', json={'handle': f'{key}.inbox@example.com', 'first_name': first,
                                                        'last_name': 'Demo', 'password': 'ExamplePassword123!'})
            assert r.status_code == 200 and r.json['ok'], r.json
            cls.c[key] = client
        cls.ids = {k: website.db.one('SELECT id FROM users WHERE handle=?', f'{k}.inbox@example.com')['id'] for k in cls.c}

    def hide_png(self):
        r = self.c['celine'].post('/api/hide', data={
            'carrier': 'image', 'automatic': '1', 'lock': '1', 'recipient': 'aya.inbox@example.com',
            'message': 'Secret for Aya only', 'format': 'PNG', 'image': (io.BytesIO(png()), 'cover.png')})
        self.assertEqual(r.status_code, 200, r.data[:200])
        return r

    def test_image_flow_download_inbox_and_only_recipient_reveals(self):
        r = self.hide_png()
        mid = r.headers['X-Stego-Auto-Id']
        self.assertEqual(r.headers['X-Stego-Inbox'], '1')
        file_bytes = r.data
        # the sender can re-download the same file and is listed under Sent
        sent = self.c['celine'].get('/api/auto/sent').json['messages']
        self.assertIn(mid, [m['id'] for m in sent])
        again = self.c['celine'].get(f'/api/auto/sent/{mid}')
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data, file_bytes)
        self.assertIn('attachment', again.headers['Content-Disposition'])
        # other accounts cannot download it, list it, or open it
        for who in ('aya', 'eve'):
            self.assertEqual(self.c[who].get(f'/api/auto/sent/{mid}').status_code, 403)
        self.assertEqual(self.c['eve'].get(f'/api/auto/{mid}').status_code, 403)
        self.assertEqual(self.c['celine'].get(f'/api/auto/{mid}').status_code, 403)
        # the recipient sees it as new once, downloads it, opens it from the inbox
        box = self.c['aya'].get('/api/auto/inbox').json['messages']
        self.assertIn(mid, [m['id'] for m in box])
        self.assertTrue(next(m for m in box if m['id'] == mid)['new'])
        self.assertFalse(next(m for m in self.c['aya'].get('/api/auto/inbox').json['messages'] if m['id'] == mid)['new'])
        dl = self.c['aya'].get(f'/api/auto/{mid}?download=1')
        self.assertEqual(dl.data, file_bytes)
        self.assertIn('attachment', dl.headers['Content-Disposition'])
        opened = self.c['aya'].post('/api/reveal', data={'carrier': 'image', 'auto_message_id': mid})
        self.assertEqual(opened.json['message'], 'Secret for Aya only')
        # the downloaded file, uploaded in Reveal with a blank password: only Aya
        def reveal(who):
            return self.c[who].post('/api/reveal', data={'carrier': 'image', 'image': (io.BytesIO(file_bytes), 'x.png')})
        self.assertEqual(reveal('aya').json['message'], 'Secret for Aya only')
        self.assertFalse(reveal('celine').json['ok'])
        self.assertFalse(reveal('eve').json['ok'])

    def test_text_copy_and_delete(self):
        r = self.c['celine'].post('/api/hide', data={
            'carrier': 'text', 'automatic': '1', 'lock': '1', 'recipient': 'aya.inbox@example.com',
            'message': 'Text secret', 'cover': 'Hello there, how are you doing today my friend?'})
        self.assertTrue(r.json['auto_inbox'])
        mid = r.json['auto_message_id']
        self.assertEqual(self.c['aya'].get(f'/api/auto/{mid}').json['text'], r.json['text'])
        self.assertEqual(self.c['aya'].post('/api/reveal', data={'carrier': 'text', 'auto_message_id': mid}).json['message'], 'Text secret')
        self.assertEqual(self.c['eve'].delete(f'/api/auto/{mid}').status_code, 403)
        self.assertEqual(self.c['celine'].delete(f'/api/auto/{mid}').status_code, 403)
        self.assertEqual(self.c['aya'].delete(f'/api/auto/{mid}').status_code, 200)
        self.assertEqual(self.c['celine'].get(f'/api/auto/sent/{mid}').status_code, 403)

    def test_sender_can_remove_sent_copy(self):
        mid = self.hide_png().headers['X-Stego-Auto-Id']
        self.assertEqual(self.c['eve'].delete(f'/api/auto/sent/{mid}').status_code, 403)
        self.assertEqual(self.c['aya'].delete(f'/api/auto/sent/{mid}').status_code, 403)
        self.assertEqual(self.c['celine'].delete(f'/api/auto/sent/{mid}').status_code, 200)
        self.assertEqual(self.c['aya'].get(f'/api/auto/{mid}').status_code, 403)

    def test_full_inbox_still_protects_for_external_sending(self):
        old = website.AUTO_MAX_MESSAGES
        website.AUTO_MAX_MESSAGES = 0
        try:
            r = self.hide_png()
        finally:
            website.AUTO_MAX_MESSAGES = old
        self.assertEqual(r.headers['X-Stego-Inbox'], '0')
        up = self.c['aya'].post('/api/reveal', data={'carrier': 'image', 'image': (io.BytesIO(r.data), 'x.png')})
        self.assertEqual(up.json['message'], 'Secret for Aya only')

    def test_people_search(self):
        c = self.c['celine']
        self.assertEqual(c.get('/api/people?q=ay').json['people'], [])        # too short to browse
        names = [p['name'] for p in c.get('/api/people?q=aya.inbox').json['people']]
        self.assertEqual(names, ['Aya Demo'])
        self.assertNotIn('Celine Demo', [p['name'] for p in c.get('/api/people?q=inbox@example').json['people']])
        self.assertEqual(c.get('/api/people?q=%25%25%25').json['people'], [])  # wildcards are not patterns
        self.assertEqual(website.app.test_client().get('/api/people?q=aya.inbox').status_code, 401)

    def test_chat(self):
        c, a, e = self.c['celine'], self.c['aya'], self.c['eve']
        aya = self.ids['aya']; celine = self.ids['celine']
        self.assertEqual(c.post(f'/api/chat/{celine}', json={'body': 'hi me'}).status_code, 404)
        self.assertEqual(c.post('/api/chat/99999', json={'body': 'hi'}).status_code, 404)
        self.assertFalse(c.post(f'/api/chat/{aya}', json={'body': '   '}).json['ok'])
        self.assertFalse(c.post(f'/api/chat/{aya}', json={'body': 'x' * 2001}).json['ok'])
        m = c.post(f'/api/chat/{aya}', json={'body': '<b>Check your inbox</b>'}).json
        self.assertTrue(m['ok'] and m['message']['mine'])
        self.assertEqual(a.get('/api/chat/unread').json['chat'], 1)
        hist = a.get(f'/api/chat/{celine}').json
        self.assertEqual([x['body'] for x in hist['messages']], ['<b>Check your inbox</b>'])
        self.assertFalse(hist['messages'][0]['mine'])
        self.assertEqual(a.get('/api/chat/unread').json['chat'], 0)     # opening the chat marks it read
        a.post(f'/api/chat/{celine}', json={'body': 'got it'})
        threads = c.get('/api/chat/threads').json['threads']
        self.assertEqual([t['user']['name'] for t in threads], ['Aya Demo'])
        self.assertEqual(threads[0]['unread'], 1)
        newer = c.get(f'/api/chat/{aya}?after={m["message"]["id"]}').json['messages']
        self.assertEqual([x['body'] for x in newer], ['got it'])
        # a third account sees none of it
        self.assertEqual(e.get(f'/api/chat/{celine}').json['messages'], [])
        self.assertEqual(e.get(f'/api/chat/{aya}').json['messages'], [])
        self.assertEqual(e.get('/api/chat/threads').json['threads'], [])

    def test_chat_rate_limit(self):
        c = self.c['eve']; aya = self.ids['aya']
        codes = [c.post(f'/api/chat/{aya}', json={'body': f'm{i}'}).status_code for i in range(website.CHAT_PER_MINUTE + 2)]
        self.assertEqual(codes[:website.CHAT_PER_MINUTE], [200] * website.CHAT_PER_MINUTE)
        self.assertEqual(codes[-1], 429)

    def test_deleting_account_removes_chat_and_inbox(self):
        k = website.app.test_client()
        k.post('/api/auth/register', json={'handle': 'gone.inbox@example.com', 'first_name': 'Gone', 'last_name': 'Demo', 'password': 'ExamplePassword123!'})
        gid = website.db.one('SELECT id FROM users WHERE handle=?', 'gone.inbox@example.com')['id']
        k.post(f'/api/chat/{self.ids["aya"]}', json={'body': 'bye'})
        website.db.run('DELETE FROM users WHERE id=?', gid)
        self.assertEqual(website.db.one('SELECT COUNT(*) AS n FROM chat_messages WHERE sender_id=?', gid)['n'], 0)


if __name__ == '__main__':
    unittest.main()
