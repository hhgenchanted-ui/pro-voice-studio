import os
import random
import subprocess
from flask import Flask, jsonify, request, send_file
from gradio_client import Client, handle_file
import imageio_ffmpeg
from ui import render_ui

app = Flask(__name__)

# يقرأ المفاتيح المجانية (مفصولة بفاصلة) من إعدادات Render ليعمل 24 ساعة بلا توقف
tokens_str = os.environ.get("HF_TOKENS", os.environ.get("HF_TOKEN", ""))
TOKENS = [t.strip() for t in tokens_str.split(",") if t.strip()]

UPLOAD_FOLDER = "/tmp/pro_voice_studio"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
TARGET_WAV = os.path.join(UPLOAD_FOLDER, "target.wav")

# قائمة سيرفرات مجانية تعمل 24 ساعة بالتناوب التلقائي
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
    return render_ui()

@app.route("/save_target", methods=["POST"])
def save_target():
    target_file = request.files.get("target")
    if not target_file:
        return jsonify({"error": "لم يتم إرسال أي ملف"}), 400

    raw_target = os.path.join(UPLOAD_FOLDER, "raw_target_upload")
    target_file.save(raw_target)
    convert_to_wav(raw_target, TARGET_WAV)

    if os.path.exists(TARGET_WAV) and os.path.getsize(TARGET_WAV) > 1000:
        return jsonify({"message": "تم حفظ البصمة الصوتية بنجاح!"})
    return jsonify({"error": "فشل معالجة الملف الصوتي، جرب ملفاً آخر"}), 400

@app.route("/clone", methods=["POST"])
def clone_voice():
    if not os.path.exists(TARGET_WAV):
        return jsonify({"error": "يرجى رفع أو تسجيل البصمة الصوتية أولاً"}), 400

    source_file = request.files.get("source")
    if not source_file:
        return jsonify({"error": "يرجى تسجيل أدائك التمثيلي أولاً"}), 400

    raw_source = os.path.join(UPLOAD_FOLDER, "raw_source.webm")
    wav_source = os.path.join(UPLOAD_FOLDER, "source.wav")
    source_file.save(raw_source)
    convert_to_wav(raw_source, wav_source)

    current_token = random.choice(TOKENS) if TOKENS else None

    for space in SPACES:
        try:
            client = Client(space, hf_token=current_token)

            if space == "Plachta/Seed-VC":
                result = client.predict(
                    source=handle_file(wav_source),
                    target=handle_file(TARGET_WAV),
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
                    handle_file(wav_source), handle_file(TARGET_WAV)
                )

            output_wav = result[0] if isinstance(result, (list, tuple)) else result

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
        jsonify({"error": "السيرفرات مزدحمة حالياً، انتظر 10 ثوانٍ واضغط استنساخ مجدداً"}),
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
    
            
            
    
    
                
    

        
                                   
        
    
    
           
