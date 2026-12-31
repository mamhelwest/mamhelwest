import os, shutil, tempfile
from urllib.parse import urlparse
from flask import Flask, request, send_file
import yt_dlp

app = Flask(__name__)
HOSTS = ("tiktok.com",)

PAGE = """<!doctype html><html lang="ku" dir="rtl"><head><meta charset="utf-8">
<meta name="google-site-verification" content="SI0-xEaz91lbfISjos9AqJPEZ5FVq17JxQA_EzkJV3w" />
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>mamhelwest - داگرتنا ڤیدیۆیێن تیکتۆکێ</title>
<meta name="description" content="ڤیدیۆیێن تیکتۆکێ بێ لۆگۆ داگرە">
<style>
body{margin:0;font-family:Tahoma,sans-serif;background:#0f3d3e;color:#fff;
min-height:100vh;display:grid;place-items:center;padding:20px;box-sizing:border-box}
main{width:100%;max-width:520px}
h1{font-size:2.6rem;margin:0 0 8px;direction:ltr;text-align:right}
input,button{width:100%;box-sizing:border-box;font:inherit;font-size:1.1rem;
padding:16px;border-radius:10px;border:0;margin-top:12px}
input{direction:ltr}
button{background:#ffc857;color:#14210f;font-weight:bold;cursor:pointer}
.err{background:#fff;color:#a11;padding:12px;border-radius:8px}
small{display:block;margin-top:20px;line-height:1.8;opacity:.85}
</style></head><body><main>
<h1>mamhelwest</h1>
<p>لینکا ڤیدیۆیێ ل ڤێرە دانە (تنێ تیکتۆک).</p>
<!--ERR-->
<form method="post" action="/download">
<input name="url" type="url" required placeholder="https://...">
<button>ڤیدیۆیێ داگرە</button>
</form>
<small>داگرتن دبیت چەند چرکەیان ڤەکێشیت. تنێ ڤیدیۆیێن خۆ یان یێن کو دەستویری هەی داگرە.</small>
</main></body></html>"""

def page(error="", code=200):
    box = f'<p class="err">{error}</p>' if error else ""
    return PAGE.replace("<!--ERR-->", box), code

@app.get("/")
def home():
    return page()

@app.post("/download")
def download():
    url = request.form.get("url", "").strip()
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https") or not any(
            host == h or host.endswith("." + h) for h in HOSTS):
        return page("ئەڤ لینکە ناهێتە قەبوولکرن.", 400)
    tmp = tempfile.mkdtemp()
    opts = {
        "outtmpl": os.path.join(tmp, "video.%(ext)s"),
        "format": "best[vcodec^=h264][acodec!=none]/bv*+ba/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "max_filesize": 200 * 1024 * 1024,
        "allowed_extractors": [".*tiktok.*"],
    }
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([url])
        files = [f for f in os.listdir(tmp) if not f.endswith(".part")]
        path = os.path.join(tmp, files[0])
        res = send_file(path, as_attachment=True,
                        download_name="mamhelwest" + os.path.splitext(path)[1])
        res.call_on_close(lambda: shutil.rmtree(tmp, ignore_errors=True))
        return res
    except Exception as e:
        app.logger.warning("download failed: %s", e)
        shutil.rmtree(tmp, ignore_errors=True)
        return page("داگرتن سەرنەکەت. دبیت ڤیدیۆ تایبەت بیت یان گەلەک مەزن بیت.", 502)
