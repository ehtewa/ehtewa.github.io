#!/usr/bin/env python3
"""بيولّد صفحة HTML لكل فيديو فيها كارت معاينة (OG tags) — بتشتغل من GitHub Actions."""
import json
import os
import time
import urllib.parse
import urllib.request

import jwt

SUPABASE = 'https://cilnxrycztmjzqypynmu.supabase.co'
APK = 'https://github.com/solygalal30-pixel/ehtewa-app/releases/download/apk-latest/app-release.apk'
sa = json.loads(os.environ['FIREBASE_SA'])

now = int(time.time())
assertion = jwt.encode({
    'iss': sa['client_email'],
    'scope': 'https://www.googleapis.com/auth/datastore',
    'aud': 'https://oauth2.googleapis.com/token',
    'iat': now,
    'exp': now + 3600,
}, sa['private_key'], algorithm='RS256')

body = urllib.parse.urlencode({
    'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer',
    'assertion': assertion,
}).encode()
token = json.loads(urllib.request.urlopen(urllib.request.Request(
    'https://oauth2.googleapis.com/token', data=body,
    headers={'Content-Type': 'application/x-www-form-urlencoded'}), timeout=30).read())['access_token']

url = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/videos?pageSize=300'
       % sa['project_id'])
docs = []
while url:
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    docs.extend(data.get('documents', []))
    url = data.get('nextPageToken') and (
        'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/videos?pageSize=300&pageToken=%s'
        % (sa['project_id'], data['nextPageToken']))


def esc(s):
    return (str(s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;').replace("'", '&#39;'))


def val(fields, key, kind='stringValue', default=''):
    f = fields.get(key) or {}
    v = f.get(kind)
    return default if v is None else v


os.makedirs('v', exist_ok=True)
written = 0
for doc in docs:
    vid = doc['name'].rsplit('/', 1)[-1]
    f = doc.get('fields', {})
    title = val(f, 'title') or 'فيديو من احتواء'
    desc = (val(f, 'description') or 'شوف الفيديو على تطبيق احتواء')[:160]
    thumb = val(f, 'thumb')
    is_free = (f.get('isFree') or {}).get('booleanValue', False)
    views = (f.get('views') or {}).get('integerValue', '0')
    page_url = 'https://solygalal30-pixel.github.io/v/%s.html' % vid

    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — احتواء</title>
<meta property="og:type" content="video.other">
<meta property="og:site_name" content="احتواء">
<meta property="og:title" content="{esc(title)} — احتواء">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(page_url)}">
{('<meta property="og:image" content="%s">' % esc(thumb)) if thumb else ''}
<meta name="twitter:card" content="{'summary_large_image' if thumb else 'summary'}">
<meta name="twitter:title" content="{esc(title)} — احتواء">
<meta name="twitter:description" content="{esc(desc)}">
{('<meta name="twitter:image" content="%s">' % esc(thumb)) if thumb else ''}
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{ margin:0; min-height:100vh; background:#0A0A0C; color:#F7F7F8; padding:16px;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Tahoma,Arial,sans-serif; }}
  .wrap {{ max-width:480px; margin:0 auto; }}
  .player {{ position:relative; width:100%; border-radius:16px; overflow:hidden; background:#141418;
    aspect-ratio:9/16; max-height:62vh; }}
  .player video, .player img {{ width:100%; height:100%; object-fit:contain; display:block; background:#000; }}
  .locked {{ position:relative; }}
  .locked img {{ filter:blur(18px); transform:scale(1.15); }}
  .lockbox {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center;
    justify-content:center; gap:10px; text-align:center; background:rgba(10,10,12,.55); padding:20px; }}
  .lockbox .icon {{ width:54px; height:54px; border-radius:50%; background:#1C1C22;
    display:flex; align-items:center; justify-content:center; font-size:24px; }}
  .lockbox p {{ margin:0; font-size:14px; }}
  .lockbox small {{ color:#8B8B93; font-size:12.5px; }}
  h1 {{ font-size:18px; margin:16px 0 6px; line-height:1.5; }}
  .meta {{ color:#8B8B93; font-size:12.5px; margin:0 0 18px; }}
  .btn {{ display:block; text-align:center; text-decoration:none; padding:15px; border-radius:14px;
    font-size:16px; font-weight:700; margin-bottom:10px; }}
  .primary {{ background:#FF4B2B; color:#fff; }}
  .ghost {{ background:#141418; color:#F7F7F8; border:1px solid #26262C; }}
  .muted {{ color:#8B8B93; font-size:11.5px; text-align:center; margin-top:14px; line-height:1.7; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="player" id="player">
    {'<img src="%s" alt="">' % esc(thumb) if (thumb and is_free) else ''}
    {('<div class="locked">%s<div class="lockbox"><div class="icon">🔒</div><p>الفيديو ده للمشتركين</p><small>اشترك في احتواء وشوف كل الفيديوهات</small></div></div>' % (('<img src="%s" alt="">' % esc(thumb)) if thumb else '')) if not is_free else ''}
  </div>
  <h1>{esc(title)}</h1>
  <p class="meta">{esc(views)} مشاهدة · {'مجاني' if is_free else 'للمشتركين'}</p>
  <a class="btn primary" href="intent://video/{vid}#Intent;scheme=ehtewa;package=com.ehtewa.ehtewa;end">افتح في التطبيق</a>
  <a class="btn ghost" href="{APK}">نزّل التطبيق (APK)</a>
  <p class="muted">{'الفيديو مجاني — شوفه هنا أو نزّل التطبيق.' if is_free else 'نزّل التطبيق واشترك عشان تشوف الفيديو كامل.'}</p>
</div>
<script>
var IS_FREE = {'true' if is_free else 'false'};
if (IS_FREE) {{
  fetch('{SUPABASE}/functions/v1/share?id={vid}')
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      if (!d.videoUrl) return;
      var p = document.getElementById('player');
      var v = document.createElement('video');
      v.src = d.videoUrl; v.controls = true; v.playsInline = true; v.preload = 'metadata';
      if ({'true' if thumb else 'false'}) v.poster = {json.dumps(thumb)};
      p.innerHTML = ''; p.appendChild(v);
    }}).catch(function(){{}});
}}
</script>
</body>
</html>
"""
    with open('v/%s.html' % vid, 'w', encoding='utf-8') as fh:
        fh.write(html)
    written += 1

# صفحة رئيسية بسيطة + صفحات قديمة تتشال لو الفيديو اتحذف
existing = set(os.listdir('v')) if os.path.isdir('v') else set()
for name in list(existing):
    if name.endswith('.html') and name != 'index.html':
        vid = name[:-5]
        if not any(d['name'].endswith('/' + vid) for d in docs):
            os.remove(os.path.join('v', name))
print('generated %d pages' % written)


# ---------- صفحات الصور ----------
def fetch_all(collection):
    u = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/%s?pageSize=300'
         % (sa['project_id'], collection))
    out = []
    while u:
        r = urllib.request.Request(u, headers={'Authorization': 'Bearer ' + token})
        d = json.loads(urllib.request.urlopen(r, timeout=60).read())
        out.extend(d.get('documents', []))
        u = d.get('nextPageToken') and (
            'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/%s?pageSize=300&pageToken=%s'
            % (sa['project_id'], collection, d['nextPageToken']))
    return out


photo_docs = fetch_all('photos')
os.makedirs('p', exist_ok=True)
photos_written = 0
for doc in photo_docs:
    pid = doc['name'].rsplit('/', 1)[-1]
    f = doc.get('fields', {})
    title = val(f, 'title') or 'صورة من احتواء'
    desc = (val(f, 'description') or 'شوف الصورة على تطبيق احتواء')[:160]
    thumb = val(f, 'thumb')
    is_free = (f.get('isFree') or {}).get('booleanValue', False)
    page_url = 'https://solygalal30-pixel.github.io/p/%s.html' % pid

    body = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — احتواء</title>
<meta property="og:type" content="article">
<meta property="og:site_name" content="احتواء">
<meta property="og:title" content="{esc(title)} — احتواء">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(page_url)}">
{('<meta property="og:image" content="%s">' % esc(thumb)) if thumb else ''}
<meta name="twitter:card" content="{'summary_large_image' if thumb else 'summary'}">
<meta name="twitter:title" content="{esc(title)} — احتواء">
{('<meta name="twitter:image" content="%s">' % esc(thumb)) if thumb else ''}
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{ margin:0; min-height:100vh; background:#0A0A0C; color:#F7F7F8; padding:16px;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Tahoma,Arial,sans-serif; }}
  .wrap {{ max-width:480px; margin:0 auto; }}
  .shot {{ position:relative; width:100%; border-radius:16px; overflow:hidden; background:#141418;
    max-height:64vh; display:flex; align-items:center; justify-content:center; }}
  .shot img {{ width:100%; height:auto; max-height:64vh; object-fit:contain; display:block; }}
  .shot.blurred img {{ filter:blur(18px); transform:scale(1.12); }}
  .lockbox {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center;
    justify-content:center; gap:10px; text-align:center; background:rgba(10,10,12,.55); padding:20px; }}
  .lockbox .icon {{ width:54px; height:54px; border-radius:50%; background:#1C1C22;
    display:flex; align-items:center; justify-content:center; font-size:24px; }}
  .lockbox p {{ margin:0; font-size:14px; }}
  .lockbox small {{ color:#8B8B93; font-size:12.5px; }}
  h1 {{ font-size:18px; margin:16px 0 6px; }}
  .meta {{ color:#8B8B93; font-size:12.5px; margin:0 0 18px; }}
  .btn {{ display:block; text-align:center; text-decoration:none; padding:15px; border-radius:14px;
    font-size:16px; font-weight:700; margin-bottom:10px; }}
  .primary {{ background:#FF4B2B; color:#fff; }}
  .ghost {{ background:#141418; color:#F7F7F8; border:1px solid #26262C; }}
  .muted {{ color:#8B8B93; font-size:11.5px; text-align:center; margin-top:14px; line-height:1.7; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="shot{' blurred' if not is_free else ''}" id="shot">
    {('<img src="%s" alt="">' % esc(thumb)) if thumb else ''}
    {('<div class="lockbox"><div class="icon">🔒</div><p>الصورة دي للمشتركين</p><small>اشترك في احتواء وشوف كل الصور</small></div>') if not is_free else ''}
  </div>
  <h1>{esc(title)}</h1>
  <p class="meta">{'مجانية' if is_free else 'للمشتركين'}</p>
  <a class="btn primary" href="intent://photo/{pid}#Intent;scheme=ehtewa;package=com.ehtewa.ehtewa;end">افتح في التطبيق</a>
  <a class="btn ghost" href="{APK}">نزّل التطبيق (APK)</a>
  <p class="muted">{'الصورة مجانية — شوفها هنا أو نزّل التطبيق.' if is_free else 'نزّل التطبيق واشترك عشان تشوف الصورة كاملة.'}</p>
</div>
<script>
if ({'true' if is_free else 'false'}) {{
  fetch('{SUPABASE}/functions/v1/share?kind=photo&id={pid}')
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      if (!d.videoUrl) return;
      var box = document.getElementById('shot');
      var im = document.createElement('img');
      im.src = d.videoUrl;
      box.innerHTML = ''; box.appendChild(im);
    }}).catch(function(){{}});
}}
</script>
</body>
</html>
"""
    with open('p/%s.html' % pid, 'w', encoding='utf-8') as fh:
        fh.write(body)
    photos_written += 1

existing_p = set(os.listdir('p')) if os.path.isdir('p') else set()
for name in list(existing_p):
    if name.endswith('.html') and name != 'index.html':
        pid = name[:-5]
        if not any(d['name'].endswith('/' + pid) for d in photo_docs):
            os.remove(os.path.join('p', name))
print('generated %d photo pages' % photos_written)
