import argparse
import hashlib
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1080, 1350
ROOT = Path(__file__).resolve().parent

def font(size, bold=False):
    candidates = [
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def clean(value, limit=180):
    value = re.sub(r'\s+', ' ', str(value or '')).strip()
    value = re.sub(r'\b(?:edad|hombres?|mujeres?|sexo|género|discapacidad|embarazo|extranjeros?)\b', '', value, flags=re.I)
    return value[:limit].strip(' ,.;')

def wrap(draw, text, font_obj, width):
    words = clean(text).split()
    lines, current = [], ''
    for word in words:
        candidate = (current + ' ' + word).strip()
        if draw.textbbox((0, 0), candidate, font=font_obj)[2] <= width:
            current = candidate
        else:
            if current: lines.append(current)
            current = word
    if current: lines.append(current)
    return lines

def render(vacancy, output):
    required = {'id', 'job_title', 'company_name'}
    missing = required - set(vacancy)
    if missing: raise ValueError('Faltan campos: ' + ','.join(sorted(missing)))
    image = Image.new('RGB', (WIDTH, HEIGHT), '#0875d1')
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill='#0875d1')
    draw.polygon([(0, 0), (WIDTH, 0), (WIDTH, 270), (0, 420)], fill='#0750a8')
    draw.polygon([(0, 1030), (WIDTH, 850), (WIDTH, HEIGHT), (0, HEIGHT)], fill='#f31824')
    for x in range(-200, WIDTH + 200, 180):
        draw.line((x, HEIGHT, x + 420, 780), fill='#ffd400', width=10)
    draw.ellipse((760, -170, 1260, 330), fill='#19a8e0')
    title_font, company_font = font(64, True), font(38, True)
    body_font, small_font = font(30), font(24)
    draw.rounded_rectangle((54, 44, 400, 112), 28, fill='white')
    draw.text((80, 62), 'RECLUTA PRONTO', fill='#0750a8', font=font(28, True))
    y = 160
    for line in wrap(draw, vacancy['job_title'], title_font, 850):
        draw.text((72, y), line, fill='white', stroke_width=2, stroke_fill='#073d82'); y += 78
    draw.rounded_rectangle((60, y + 8, 930, y + 80), 20, fill='#f31824')
    draw.text((86, y + 20), clean(vacancy['company_name']), fill='white', font=company_font); y += 115
    if vacancy.get('pay_confirmed') and vacancy.get('weekly_pay'):
        draw.rounded_rectangle((60, y, 820, y + 112), 24, fill='#ffd400', outline='#073d82', width=6)
        draw.text((90, y + 25), f"${float(vacancy['weekly_pay']):,.0f} MXN SEMANALES", fill='#e51b23', font=font(36, True)); y += 150
    elif vacancy.get('reported_weekly_quote'):
        draw.rounded_rectangle((60, y, 820, y + 112), 24, fill='#ffd400', outline='#073d82', width=6)
        draw.text((90, y + 25), clean(vacancy['reported_weekly_quote'], 34), fill='#e51b23', font=font(30, True)); y += 150
    sections = [('UBICACIÓN', vacancy.get('work_location') or vacancy.get('municipality')), ('HORARIO', vacancy.get('schedule_text')), ('PRESTACIONES', vacancy.get('benefits')), ('TRANSPORTE', vacancy.get('transport_routes'))]
    for label, value in sections:
        value = clean(value)
        if not value: continue
        draw.rounded_rectangle((58, y - 8, 1020, y + 40), 18, fill='#073d82')
        draw.text((82, y), label, fill='#ffd400', font=font(22, True)); y += 55
        for line in wrap(draw, value, body_font, 900)[:3]:
            draw.text((82, y), line, fill='#102c5c', font=body_font); y += 40
        y += 18
    draw.rounded_rectangle((60, 1160, 1020, 1270), 26, fill='#19bf53', outline='white', width=6)
    draw.text((90, 1184), 'POSTÚLATE POR WHATSAPP', fill='white', font=font(34, True))
    draw.text((90, 1230), '81 1986 1768', fill='white', font=font(32, True))
    draw.text((72, 1300), 'Información basada en datos empresariales verificados.', fill='white', font=small_font)
    image.save(output, 'PNG', optimize=True)

def package(input_path, output_dir):
    vacancy = json.loads(Path(input_path).read_text(encoding='utf-8'))
    safe = {k: vacancy.get(k) for k in ('id','job_title','company_name','municipality','work_location','schedule_text','benefits','transport_routes','weekly_pay','pay_confirmed','pay_basis','reported_weekly_quote')}
    safe['id'] = str(safe['id'])
    campaign_id = hashlib.sha256(json.dumps(safe, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    target = Path(output_dir) / campaign_id
    target.mkdir(parents=True, exist_ok=True)
    png = target / 'flyer.png'
    render(safe, png)
    (target / 'vacancy.json').write_text(json.dumps(safe, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    copy = target / 'advertising.txt'
    copy.write_text(f"{clean(safe['job_title'])} en {clean(safe['company_name'])}.\n{clean(safe.get('work_location') or safe.get('municipality'))}\nPostúlate por WhatsApp al 81 1986 1768.", encoding='utf-8')
    (target / 'publish-instructions.txt').write_text('Publicar únicamente flyer.png. No rediseñar, sustituir ni añadir datos. Respetar reglas y permisos del grupo.', encoding='utf-8')
    files = {}
    for path in sorted(target.iterdir()):
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {'campaign_id': campaign_id, 'created_at': datetime.now(timezone.utc).isoformat(), 'image': 'flyer.png', 'files': files, 'distribution': 'recluta-pronto-campaigns GitHub Release'}
    (target / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    archive = Path(output_dir) / f'{campaign_id}.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(target.iterdir()): z.write(path, path.name)
    return {'campaign_id': campaign_id, 'package': str(archive), 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'image': str(png)}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('input'); parser.add_argument('--output-dir', default='dist'); args = parser.parse_args()
    print(json.dumps(package(args.input, args.output_dir), ensure_ascii=False))
