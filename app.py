import os
import tempfile
from flask import Flask, request, jsonify
import yt_dlp

app = Flask(__name__)


def get_cookie_file():
    cookies = os.environ.get("YTDL_COOKIES")
    if not cookies or not cookies.strip():
        return None
    fd, path = tempfile.mkstemp(prefix="yt_cookies_", suffix=".txt", dir="/tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(cookies)
    return path


def clean_url(raw_url):
    if not raw_url:
        return ""
    return raw_url.strip().strip("'\"")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "service": "converter-api"})


@app.route("/convert", methods=["GET", "POST", "OPTIONS"])
def convert():
    if request.method == "OPTIONS":
        return "", 204

    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        url = clean_url(data.get("url", ""))
    else:
        url = clean_url(request.args.get("url", ""))

    if not url:
        return jsonify({"error": "URL mancante"}), 400

    cookie_path = get_cookie_file()
    ydl_opts = {
        "format": "bestaudio/best",
        "quiet": True,
        "no_warnings": False,
        "noplaylist": True,
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return jsonify({
                "title": info.get("title"),
                "duration": info.get("duration"),
                "url": info.get("url"),
                "ext": info.get("ext"),
                "thumbnail": info.get("thumbnail"),
            })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cookie_path and os.path.exists(cookie_path):
            os.remove(cookie_path)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
