import os, re, hashlib, secrets, random, io, base64
from datetime import datetime, date
from flask import Flask, request, render_template, session, make_response
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
VERIFY_TOKEN = 'TUSUR-YATSYNA-20261108-E11C7148'

def normalize_html(html: str) -> str:
    return '\n'.join(re.sub(r'\s+', ' ', line.strip()) for line in html.split('\n') if line.strip())

@app.route('/verify')
def verify():
    html = f'''<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Verification</title></head>
<body>
<h1>Verification</h1>
<p>Token: {VERIFY_TOKEN}</p>
<p>Date: {date.today().isoformat()}</p>
</body>
</html>'''
    response = make_response(html)
    response.headers['X-Verify-Hash'] = hashlib.sha256(normalize_html(html).encode('utf-8')).hexdigest()
    response.headers['Cache-Control'] = 'no-store'
    return response

def generate_captcha():
    a, b = random.randint(1, 10), random.randint(1, 10)
    session['captcha_answer'] = str(a+b)
    return f'{a} + {b} = ?'

def change_contrast(image_np, contrast_level):
    return np.clip((image_np - 0.5) * contrast_level + 0.5, 0, 1)

def encode_png(image):
    buf = io.BytesIO()
    image.save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')

def save_histogram(image_np, title):
    fig = Figure(figsize=(6, 3), layout='tight')
    ax = fig.subplots()
    img = (image_np * 255).astype(np.uint8)
    for i, color in enumerate(('red', 'green', 'blue')):
        ax.plot(np.bincount(img[:,:,i].ravel(), minlength=256), color=color, label=color.upper()[0])
    ax.set(title=title, xlabel='Интенсивность пикселя', ylabel='Количество пикселей', xlim=(0,255))
    ax.legend(); ax.grid(alpha=.2)
    buf = io.BytesIO(); fig.savefig(buf, format='png', dpi=110)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')

def add_timestamp_and_hash(image, add_timestamp, add_hash):
    if not (add_timestamp or add_hash): return image
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    text = ('Создано: '+stamp if add_timestamp else '')
    if add_hash: text += ('\n' if text else '') + 'Hash: '+hashlib.sha256(stamp.encode()).hexdigest()[:8]
    draw = ImageDraw.Draw(image)
    try: font = ImageFont.truetype('DejaVuSans.ttf', max(10, min(24, image.width//35)))
    except OSError: font = ImageFont.load_default()
    box = draw.multiline_textbbox((0,0), text, font=font)
    w,h = box[2]-box[0],box[3]-box[1]
    x,y=max(0,image.width-w-12),max(0,image.height-h-12)
    draw.rectangle((max(0,x-4),max(0,y-4),image.width,image.height),fill='black')
    draw.multiline_text((x,y-box[1]),text,font=font,fill='white')
    return image

def process_image(file, contrast, timestamp, add_hash):
    with Image.open(file) as source:
        if source.width*source.height > 12_000_000: raise ValueError('Изображение слишком большое (максимум 12 Мп).')
        original = source.convert('RGB')
    arr = np.asarray(original)/255.0
    modified = Image.fromarray(np.rint(change_contrast(arr,contrast)*255).astype(np.uint8))
    modified = add_timestamp_and_hash(modified,timestamp,add_hash)
    return dict(original=encode_png(original), modified=encode_png(modified), hist_original=save_histogram(arr,'Исходное изображение'), hist_modified=save_histogram(np.asarray(modified)/255.0,'Обработанное изображение'), size=original.size, contrast=contrast, timestamp=timestamp, add_hash=add_hash)

@app.get('/')
def index():
    return render_template('index.html', captcha=generate_captcha())

@app.post('/process')
def process():
    answer = session.pop('captcha_answer', None)
    try:
        if answer is None or request.form.get('captcha','').strip()!=answer: raise ValueError('Неверный ответ на капчу.')
        file = request.files.get('image')
        if not file or not file.filename: raise ValueError('Выберите изображение.')
        if file.filename.rsplit('.',1)[-1].lower() not in {'png','jpg','jpeg','gif','bmp'}: raise ValueError('Неподдерживаемый формат.')
        contrast=float(request.form.get('contrast','1'))
        if not 0.1 <= contrast <= 3: raise ValueError('Контраст должен быть от 0.1 до 3.0.')
        result=process_image(file.stream,contrast,'add_timestamp' in request.form,'add_hash' in request.form)
        return render_template('result.html', result=result)
    except (ValueError, OSError, Image.DecompressionBombError) as e:
        return render_template('index.html',captcha=generate_captcha(),error=str(e)),400

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
