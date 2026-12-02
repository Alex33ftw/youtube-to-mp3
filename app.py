import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

import imageio_ffmpeg
import nodejs_wheel
from flask import Flask, jsonify, request, send_file
from waitress import serve
from yt_dlp.utils import sanitize_filename


app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=4096, TRUSTED_HOSTS=["localhost", "127.0.0.1"])
slots = BoundedSemaphore(2)
BITRATES = {"128", "192", "320"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


class ConversionError(Exception):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


def youtube_url(value):
    message = "Enter a YouTube link to a single video."
    if not isinstance(value, str) or len(value) > 2048:
        raise ConversionError(message, 400)
    value = value.strip()
    try:
        url = urlsplit(value if "://" in value else "https://" + value)
        if url.scheme not in {"http", "https"} or url.username is not None or url.port:
            raise ValueError
        path = url.path.strip("/").split("/")
        if url.hostname in {"youtu.be", "www.youtu.be"} and len(path) == 1:
            video_id = path[0]
        elif url.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
            if path == ["watch"]:
                video_id = parse_qs(url.query).get("v", [""])[0]
            elif len(path) == 2 and path[0] in {"shorts", "embed", "live"}:
                video_id = path[1]
            else:
                raise ValueError
        else:
            raise ValueError
        if not VIDEO_ID.fullmatch(video_id):
            raise ValueError
    except ValueError:
        raise ConversionError(message, 400) from None
    return "https://www.youtube.com/watch?v=" + video_id


def fetch_audio(url, folder):
    package = Path(nodejs_wheel.__file__).resolve().parent
    node = package / ("node.exe" if os.name == "nt" else "bin/node")
    command = [
        sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
        "--js-runtimes", f"node:{node}", "--socket-timeout", "20",
        "--retries", "2", "--fragment-retries", "2", "--no-progress", "--no-cache-dir",
        "--no-simulate", "--fixup", "never", "--encoding", "utf-8",
        "--match-filters", "!is_live & duration <= 1800",
        "--max-filesize", "128M", "-f", "bestaudio/best",
        "-o", str(folder / "source.%(ext)s"), "--print", "after_move:%(title)j", "--", url,
    ]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=360)
    if result.returncode:
        if "confirm you" in result.stderr.lower() or "429" in result.stderr:
            raise ConversionError("YouTube declined the request from this network. Try again later.", 502)
        raise ConversionError("Couldn’t retrieve the video. Check that it plays publicly and try again.")
    files = list(folder.glob("source.*"))
    if not result.stdout.strip() or len(files) != 1 or files[0].suffix in {".part", ".ytdl"}:
        raise ConversionError("Choose a finished video up to 30 minutes long with a source under 128 MiB.")
    return files[0], json.loads(result.stdout.strip().splitlines()[-1])


def encode_mp3(source, title, bitrate, output):
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error",
        "-protocol_whitelist", "file,pipe", "-i", str(source), "-map", "0:a:0",
        "-vn", "-map_metadata", "-1", "-metadata", f"title={title}",
        "-codec:a", "libmp3lame", "-b:a", bitrate + "k", "-t", "1800", str(output),
    ]
    result = subprocess.run(command, capture_output=True, timeout=180)
    if result.returncode or not output.is_file():
        raise ConversionError("Couldn’t encode the audio from this video.")


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/convert")
def convert():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send a video link and bitrate as JSON."), 400
    try:
        url = youtube_url(data.get("url"))
        bitrate = str(data.get("bitrate", "192"))
        if bitrate not in BITRATES:
            raise ConversionError("Choose 128, 192 or 320 kbps.", 400)
        if not slots.acquire(blocking=False):
            raise ConversionError("Both converters are busy. Try again shortly.", 429)
        try:
            with TemporaryDirectory(prefix="tapedeck-") as tmp:
                folder = Path(tmp)
                source, title = fetch_audio(url, folder)
                output = folder / "track.mp3"
                encode_mp3(source, title, bitrate, output)
                audio = io.BytesIO(output.read_bytes())
        finally:
            slots.release()
    except ConversionError as error:
        return jsonify(error=str(error)), error.status
    except subprocess.TimeoutExpired:
        return jsonify(error="The conversion timed out. Try a shorter video."), 504
    filename = sanitize_filename(title, restricted=False)[:120].strip(". ") or "audio"
    filename = re.sub(r'[\x00-\x1f\x7f<>:"/\\|?*]', "_", filename)
    response = send_file(audio, mimetype="audio/mpeg", as_attachment=True, download_name=filename + ".mp3")
    response.cache_control.no_store = True
    return response


if __name__ == "__main__":
    print("Open http://127.0.0.1:8765", flush=True)
    serve(app, host="127.0.0.1", port=8765, threads=6, max_request_body_size=4096)
