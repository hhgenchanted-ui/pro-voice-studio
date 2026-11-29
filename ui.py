HTML_UI = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pro Voice Studio - استنساخ الصوت بنفس المشاعر</title>
    <style>
        body { background-color: #0d1117; color: #f0f6fc; font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 15px; display: flex; flex-direction: column; align-items: center; }
        .card { background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 20px; width: 100%; max-width: 480px; margin-bottom: 18px; box-sizing: border-box; }
        h2 { font-size: 1.15rem; margin-top: 0; text-align: center; color: #58a6ff; }
        input[type="file"] { width: 100%; background: #0d1117; border: 1px solid #30363d; color: #c9d1d9; padding: 10px; border-radius: 8px; margin-bottom: 12px; box-sizing: border-box; }
        .btn-row { display: flex; gap: 10px; margin-bottom: 12px; }
        button { width: 100%; padding: 12px; border: none; border-radius: 8px; font-weight: bold; font-size: 1rem; cursor: pointer; transition: 0.2s; }
        .btn-blue { background: #1f6feb; color: white; }
        .btn-blue:hover { background: #388bfd; }
        .btn-red { background: #da3633; color: white; }
        .btn-gray { background: #30363d; color: white; }
        .status { text-align: center; font-size: 0.9rem; margin-top: 8px; min-height: 22px; }
        .ok { color: #3fb950; }
        .err { color: #f85149; }
        audio { width: 100%; margin-top: 12px; border-radius: 8px; }
    </style>
</head>
<body>

    <div class="card">
        <h2>1️⃣ البصمة الصوتية (الصوت المستهدف)</h2>
        <input type="file" id="targetFile" accept="audio/*,video/*">
        <button class="btn-blue" onclick="uploadTarget()">💾 رفع وحفظ البصمة من ملف</button>
        <div class="btn-row" style="margin-top: 12px;">
            <button class="btn-red" id="recTargetBtn" onclick="toggleRecord('target')">🔴 تسجيل البصمة</button>
            <button class="btn-gray" id="stopTargetBtn" onclick="stopRecord('target')" disabled>⏹️ حفظ البصمة</button>
        </div>
        <div id="targetStatus" class="status"></div>
    </div>

    <div class="card">
        <h2>2️⃣ الدبلجة التمثيلية (استنساخ الصوت بنفس مشاعرك)</h2>
        <div class="btn-row">
            <button class="btn-red" id="recSourceBtn" onclick="toggleRecord('source')">🔴 ابدأ التمثيل</button>
            <button class="btn-gray" id="stopSourceBtn" onclick="stopRecord('source')" disabled>⏹️ إيقاف</button>
        </div>
        <div id="sourceStatus" class="status"></div>
        <audio id="previewAudio" controls></audio>
        <br><br>
        <button class="btn-blue" id="cloneBtn" onclick="cloneVoice()">✨ استنساخ الصوت بنفس مشاعري</button>
        <div id="cloneStatus" class="status"></div>
        <audio id="resultAudio" controls></audio>
    </div>

<script>
    let mediaRecorder;
    let audioChunks = new Array();
    let sourceBlob = null;
    let currentMode = '';

    async function uploadTarget() {
        const fileInput = document.getElementById('targetFile');
        const status = document.getElementById('targetStatus');
        if (!fileInput.files.length) {
            status.innerHTML = '<span class="err">❌ اختر ملف صوت أو فيديو أولاً</span>';
            return;
        }
        
        const formData = new FormData();
        formData.append('target', fileInput.files.item(0));
        status.innerHTML = '⏳ جاري رفع وحفظ البصمة...';
        
        try {
            const res = await fetch('/save_target', { method: 'POST', body: formData });
            const data = await res.json();
            if (res.ok) status.innerHTML = '<span class="ok">✅ ' + data.message + '</span>';
            else status.innerHTML = '<span class="err">❌ ' + (data.error || 'خطأ في الحفظ') + '</span>';
        } catch (e) {
            status.innerHTML = '<span class="err">❌ خطأ اتصال بالسيرفر</span>';
        }
    }

    async function toggleRecord(mode) {
        currentMode = mode;
        audioChunks = new Array();
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
            mediaRecorder.onstop = async () => {
                const blob = new Blob(audioChunks, { type: 'audio/webm' });
                if (mode === 'target') {
                    const formData = new FormData();
                    formData.append('target', blob, 'target.webm');
                    document.getElementById('targetStatus').innerHTML = '⏳ جاري حفظ البصمة المسجلة...';
                    const res = await fetch('/save_target', { method: 'POST', body: formData });
                    const data = await res.json();
                    document.getElementById('targetStatus').innerHTML = res.ok ? '<span class="ok">✅ ' + data.message + '</span>' : '<span class="err">❌ ' + data.error + '</span>';
                } else {
                    sourceBlob = blob;
                    document.getElementById('previewAudio').src = URL.createObjectURL(blob);
                    document.getElementById('sourceStatus').innerHTML = '<span class="ok">✅ تم تسجيل الأداء - اسمعه بالأسفل</span>';
                }
            };
            mediaRecorder.start();
            document.getElementById(mode === 'target' ? 'recTargetBtn' : 'recSourceBtn').disabled = true;
            document.getElementById(mode === 'target' ? 'stopTargetBtn' : 'stopSourceBtn').disabled = false;
        } catch (e) {
            alert('يرجى السماح بالوصول للميكروفون');
        }
    }

    function stopRecord(mode) {
        if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
        document.getElementById(mode === 'target' ? 'recTargetBtn' : 'recSourceBtn').disabled = false;
        document.getElementById(mode === 'target' ? 'stopTargetBtn' : 'stopSourceBtn').disabled = true;
    }

    async function cloneVoice() {
        const status = document.getElementById('cloneStatus');
        const btn = document.getElementById('cloneBtn');
        if (!sourceBlob) {
            status.innerHTML = '<span class="err">❌ سجل أداءك التمثيلي أولاً</span>';
            return;
        }

        const formData = new FormData();
        formData.append('source', sourceBlob, 'source.webm');
        
        btn.disabled = true;
        status.innerHTML = '⏳ جاري استنساخ الصوت بنفس مشاعرك (قد يستغرق 20 ثانية)...';

        try {
            const res = await fetch('/clone', { method: 'POST', body: formData });
            const data = await res.json();
            if (res.ok && data.audio_url) {
                status.innerHTML = '<span class="ok">✅ تم الاستنساخ بنجاح!</span>';
                const audioEl = document.getElementById('resultAudio');
                audioEl.src = data.audio_url + '?t=' + new Date().getTime();
                audioEl.play();
            } else {
                status.innerHTML = '<span class="err">❌ ' + (data.error || 'فشل الاستنساخ') + '</span>';
            }
        } catch (e) {
            status.innerHTML = '<span class="err">❌ خطأ اتصال بالسيرفر</span>';
        }
        btn.disabled = false;
    }
</script>
</body>
</html>
"""

def render_ui():
    return HTML_UI
    
