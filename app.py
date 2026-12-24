import os
import tempfile
from flask import Flask, request, jsonify, send_file, render_template_string
import yt_dlp

app = Flask(__name__)

HTML_PAGE = """
<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Convertitore Video</title>
  <style>
    body { font-family: sans-serif; background: #0f172a; color: #f8fafc; display: grid; place-items: center; min-height: 100vh; margin: 0; }
    .box { width: 100%; max-width: 460px; background: #1e293b; padding: 24px; border-radius: 14px; }
    input { width: 100%; padding: 12px; border-radius: 8px; border: 0; margin-bottom: 12px; box-sizing: border-box; }
    .row { display: flex; gap: 10px; }
    button { flex: 1; padding: 12px; border: 0; border-radius: 8px; font-weight: 700; cursor: pointer; }
    #status { margin-top: 12px; font-size: 14px; color: #cbd5e1; }
  </style>
</head>
<body>
  <div class="box">
    <h2>Convertitore Video</h2>
    <input id="url" type="url" placeholder="Incolla link YouTube o TikTok" required />
    <div class="row">
      <button onclick="startConvert('mp3')">Scarica MP3</button>
      <button onclick="startConvert('mp4')">Scarica MP4</button>
    </div>
    <div id="status"></div>
  </div>
  <script>
    async function startConvert(format) {
      const url = document.getElementById('url').value.trim();
      const status = document.getElementById('status');
      if (!url) { status.textContent = 'Inserisci un link.'; return; }
      status.textContent = 'Conversione in corso... (se era in pausa può volerci fino a 1 min)';
      try {
        const res = await fetch('/convert', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url, format })
        });
        if (!res.ok) { status.textContent = 'Errore durante la conversione.'; return; }
        const blob = await res.blob();
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = `video.${format}`;
        a.click();
        status.textContent = 'Download avviato.';
      } catch (e) {
        status.textContent = 'Errore di rete.';
      }
    }
  </script>
</body>
</html>
"""

@app.get("/")
def home():
    return render_template_string(HTML_PAGE)

@app.post("/convert")
def convert():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    fmt = (data.get("format") or "mp3").lower()
    if not url or fmt not in ("mp3", "mp4"):
        return jsonify({"error": "Richiesta non valida"}), 400

    tmpdir = tempfile.mkdtemp()
    out_tmpl = os.path.join(tmpdir, "output.%(ext)s")

    ydl_opts = {
        "outtmpl": out_tmpl,
        "noplaylist": True,
        "quiet": True,
    }
    if fmt == "mp3":
        ydl_opts.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
    else:
        ydl_opts.update({
            "format": "best[ext=mp4]/best",
        })

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        final_file = os.path.join(tmpdir, f"output.{fmt}")
        if not os.path.exists(final_file):
            files = [os.path.join(tmpdir, f) for f in os.listdir(tmpdir)]
            final_file = files[0]
        return send_file(final_file, as_attachment=True, download_name=f"convertito.{fmt}")
    except Exception as e:
        return jsonify({"error": str(e)}), 500
