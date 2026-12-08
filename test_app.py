import unittest, hashlib, io
from PIL import Image
from app import app, normalize_html, VERIFY_TOKEN
class Tests(unittest.TestCase):
    def test_verify(self):
        r=app.test_client().get('/verify')
        self.assertEqual(r.status_code,200)
        self.assertIn(VERIFY_TOKEN,r.get_data(as_text=True))
        self.assertEqual(r.headers['X-Verify-Hash'],hashlib.sha256(normalize_html(r.get_data(as_text=True)).encode()).hexdigest())
    def test_processing(self):
        with app.test_client() as c:
            self.assertEqual(c.get('/').status_code,200)
            with c.session_transaction() as s: answer=s['captcha_answer']
            b=io.BytesIO(); Image.new('RGB',(300,200),'red').save(b,'PNG'); b.seek(0)
            r=c.post('/process',data={'image':(b,'test.png'),'captcha':answer,'contrast':'2','add_timestamp':'on','add_hash':'on'})
            self.assertEqual(r.status_code,200)
            self.assertIn(b'data:image/png;base64,',r.data)
if __name__=='__main__': unittest.main()
