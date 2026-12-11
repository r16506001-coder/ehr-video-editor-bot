
import os
import requests
import subprocess
import tempfile
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "")
API = f"https://api.telegram.org/bot{TOKEN}"

def send_message(chat_id, text):
    requests.post(
        f"{API}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=30
    )

def edit_video(file_path, output_path):
    cmd = [
        "ffmpeg", "-y", "-i", file_path,
        "-vf",
        "scale=1280:720:force_original_aspect_ratio=decrease,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
        "drawtext=text='SUBSCRIBE NOW!':fontcolor=white:"
        "fontsize=38:box=1:boxcolor=green:"
        "x=(w-text_w)/2:y=20,"
        "drawtext=text='SUBSCRIBE':fontcolor=white:"
        "fontsize=32:box=1:boxcolor=green:"
        "x=(w-text_w)/2:y=h-60",
        "-c:v", "libx264", "-preset", "ultrafast",
        "-crf", "28", "-c:a", "aac",
        "-b:a", "96k", "-movflags", "+faststart",
        output_path
    ]
    subprocess.run(cmd, check=True, timeout=1800)

@app.route("/", methods=["GET"])
def home():
    return "ER Video Editor Bot is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json or {}
    message = data.get("message", {})
    chat_id = message.get("chat", {}).get("id")

    if not chat_id:
        return "OK"

    video = message.get("video")

    if not video:
        send_message(chat_id, "আমাকে একটি ভিডিও পাঠাও।")
        return "OK"

    if video.get("file_size", 0) > 20 * 1024 * 1024:
        send_message(chat_id, "ফ্রি Bot API-তে ২০ MB-এর বেশি ভিডিও নেওয়া যাচ্ছে না।")
        return "OK"

    send_message(chat_id, "ভিডিও পেয়েছি! এডিট শুরু করছি।")

    try:
        file_info = requests.get(
            f"{API}/getFile",
            params={"file_id": video["file_id"]},
            timeout=30
        ).json()

        file_path = file_info["result"]["file_path"]
        download_url = (
            f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"
        )

        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "input.mp4")
            output = os.path.join(folder, "edited.mp4")

            r = requests.get(download_url, timeout=180)
            r.raise_for_status()

            with open(source, "wb") as f:
                f.write(r.content)

            edit_video(source, output)

            with open(output, "rb") as f:
                requests.post(
                    f"{API}/sendVideo",
                    data={"chat_id": chat_id},
                    files={"video": ("edited.mp4", f, "video/mp4")},
                    timeout=300
                )

    except Exception:
        send_message(chat_id, "দুঃখিত! ভিডিও এডিট করা যায়নি। ছোট ভিডিও দিয়ে আবার চেষ্টা করো।")

    return "OK"
