import os, tempfile, shutil
from flask import Flask, request, send_file, jsonify, after_this_request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok"})

@app.post("/converti")
def converti():
    data = request.get_json(force=True)
    url = data.get("url", "").strip()
    fmt = data.get("format", "mp3").lower()
    if not url:
        return jsonify({"error": "Manca il link"}), 400
    if fmt not in ("mp3", "mp4"):
        return jsonify({"error": "Formato non valido"}), 400

    tmp_dir = tempfile.mkdtemp()
    out_tmpl = os.path.join(tmp_dir, "output.%(ext)s")

    if fmt == "mp3":
        opts = {
            "format": "bestaudio/best",
            "outtmpl": out_tmpl,
            "noplaylist": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    else:
        opts = {
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "outtmpl": out_tmpl,
            "noplaylist": True,
            "merge_output_format": "mp4",
        }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = ydl.prepare_filename(info)
            if fmt == "mp3":
                path = os.path.splitext(path)[0] + ".mp3"

        @after_this_request
        def cleanup(response):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return response

        return send_file(path, as_attachment=True, download_name=f"download.{fmt}")
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
