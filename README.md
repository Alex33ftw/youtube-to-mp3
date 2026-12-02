# Tape Deck

A local web app that converts a YouTube video to a downloadable MP3. Paste a watch, Shorts, YouTube Music, or youtu.be link, choose 128, 192, or 320 kbps, select **Convert to MP3**, then **Download MP3**.

## Run on Windows

Install 64-bit Python 3.11 or newer. In PowerShell, open the repository folder and run the following commands.

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\install-shortcut.ps1
~~~

Double-click **Tape Deck** on your desktop. The shortcut opens your default browser and starts the converter in the background if needed. Keep the repository folder in place. For a terminal session instead, run the app with .\.venv\Scripts\python.exe app.py.

## Run on macOS or Linux

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
~~~

Open **http://127.0.0.1:8765**. Keep the terminal running while converting. Press **Ctrl+C** to stop. For later sessions, run just the last command.

## How it works

The browser sends the link and bitrate to a Python server on your computer. The server retrieves the source with yt-dlp, encodes the audio with FFmpeg, and returns a titled MP3. Dependencies include the Node.js runtime and FFmpeg binary on supported platforms. Each conversion uses a temporary directory that is cleaned up after processing.

Tape Deck handles single, publicly playable videos up to 30 minutes long and requests sources up to 128 MiB. Playlist links that include a video ID convert that video. Private videos, ongoing livestreams, and videos requiring sign-in are unsupported. YouTube may also decline requests from some networks. Use videos you have permission to download.

If a previously working public video stops converting, update the extractor using your virtual environment's Python and restart the app.

~~~sh
python -m pip install --upgrade "yt-dlp[default]"
~~~
