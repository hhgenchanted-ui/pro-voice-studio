import os
import subprocess
from flask import Flask, jsonify, request, send_file
from gradio_client import Client, handle_file
import imageio_ffmpeg
import ui

app = Flask(__name__)

HF_TOKEN = os.environ.get("HF_TOKEN", None)
UPLOAD_FOLDER = "/tmp/pro_voice_studio"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

SPACES = [
    "Plachta/Seed-VC",
    "tonyassi/voice-clone",
    "myshell-ai/OpenVoiceV2",
    "fffiloni/FreeVC",
]

def convert_to_wav(input_path, output_path):
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        input_path,
        "-ar",
        "22050",
        "-ac",
        "1",
        output_path,
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

@app.route("/")
def index():
    for attr in dir(ui):
        if not attr.startswith("__"):
            val = getattr(ui, attr)
            if callable(val):
                return val()
            if isinstance(val, str) and ("<html" in val.lower() or "<!doctype" in val.lower()):
                return val
    return "واجهة التطبيق جاهزة"

@app.route("/clone", methods=["POST"])
def clone_voice():
    source_file = request.files.get("source")
    target_file = request.files.get("target")

    if not source_file or not target_file:
        return jsonify({"error": "يرجى توفير ملف الأداء الصوتي وملف البصمة"}), 400

    raw_source = os.path.join(UPLOAD_FOLDER, "raw_source.webm")
    raw_target = os.path.join(UPLOAD_FOLDER, "raw_target.webm")
    wav_source = os.path.join(UPLOAD_FOLDER, "source.wav")
    wav_target = os.path.join(UPLOAD_FOLDER, "target.wav")

    source_file.save(raw_source)
    target_file.save(raw_target)

    convert_to_wav(raw_source, wav_source)
    convert_to_wav(raw_target, wav_target)

    for space in SPACES:
        try:
            client = Client(space, hf_token=HF_TOKEN)

            if space == "Plachta/Seed-VC":
                result = client.predict(
                    source=handle_file(wav_source),
                    target=handle_file(wav_target),
                    diffusion_steps=25,
                    length_adjust=1.0,
                    inference_cfg_rate=0.7,
                    f0_condition=True,
                    auto_f0_adjust=True,
                    pitch_shift=0,
                    api_name="/predict",
                )
            else:
                result = client.predict(
                    handle_file(wav_source), handle_file(wav_target)
                )

            output_wav = result if isinstance(result, (list, tuple)) else result

            final_mp3 = os.path.join(UPLOAD_FOLDER, "output.mp3")
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ffmpeg_exe, "-y", "-i", output_wav, final_mp3],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            return jsonify({"status": "success", "audio_url": "/get_audio"})

        except Exception:
            continue

    return (
        jsonify({"error": "جميع السيرفرات مزدحمة حالياً، يرجى المحاولة بعد دقيقة"}),
        503,
    )

@app.route("/get_audio")
def get_audio():
    final_mp3 = os.path.join(UPLOAD_FOLDER, "output.mp3")
    if os.path.exists(final_mp3):
        return send_file(final_mp3, mimetype="audio/mpeg", as_attachment=True)
    return "الملف غير موجود", 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
            
            
    
    
                
    

        
                                   
        
    
    
           
