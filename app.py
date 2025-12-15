from flask import Flask, request, jsonify, render_template_string
from groq import Groq
import os, re

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
app = Flask(__name__)
chat_memory = []

MAKER_QUESTIONS = [
    "who is your maker","who made you","who created you","tumhara maker kaun hai"
]

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EHSAAN.BOT</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0f1724;color:white;font-family:system-ui}
header{padding:12px;text-align:center;background:#020617;font-weight:bold}
#chat{height:75vh;overflow-y:auto;padding:12px}
.bubble{max-width:90%;padding:12px;margin:10px 0;border-radius:14px;
animation:fade .3s ease}
@keyframes fade{from{opacity:0;transform:translateY(10px)}to{opacity:1}}
.user{background:#2563eb;margin-left:auto}
.bot{background:#020617;border:1px solid #1e293b;position:relative}
.copy{position:absolute;top:6px;right:6px;font-size:12px;padding:4px 6px;
border:none;border-radius:6px;background:#22c55e;cursor:pointer}
pre{background:black;padding:10px;border-radius:8px;white-space:pre-wrap}
#controls,#input{background:#020617;padding:8px;display:flex;gap:6px}
#input{position:fixed;bottom:0;width:100%}
input{flex:1;padding:10px;font-size:16px;border-radius:8px;border:none}
button{padding:10px;border:none;border-radius:8px;font-size:18px}
#mic{background:#ef4444;color:white}
#send{background:#22c55e;color:white}
</style>
</head>

<body>
<header>🤖 EHSAAN.BOT</header>
<div id="chat"></div>

<div id="controls">
🔊 <input type="range" id="vol" min="0" max="1" step="0.1" value="1">
<select id="voice">
<option value="female">Female</option>
<option value="male">Male</option>
</select>
</div>

<div id="input">
<button id="mic" onclick="mic()">🎤</button>
<input id="msg" placeholder="Type or speak...">
<button id="send" onclick="send()">➤</button>
</div>

<script>
let rec, state=0, synth=speechSynthesis;

if('webkitSpeechRecognition'in window){
 rec=new webkitSpeechRecognition();
 rec.continuous=true;
 rec.onresult=e=>msg.value=e.results[e.results.length-1][0].transcript;
}

function mic(){
 if(state==0){rec.start();mic.innerText="🔴";state=1}
 else if(state==1){rec.stop();mic.innerText="🔇";state=2}
 else{synth.cancel();mic.innerText="🎤";state=0}
}

function lang(t){return /[\\u0900-\\u097F]/.test(t)?"hi-IN":"en-US"}

function speak(t){
 synth.cancel();
 let u=new SpeechSynthesisUtterance(t);
 u.lang=lang(t); u.volume=vol.value;
 let v=synth.getVoices().find(x=>x.lang==u.lang && x.name.toLowerCase().includes(voice.value));
 if(v)u.voice=v;
 synth.speak(u);
}

function copy(btn){
 navigator.clipboard.writeText(btn.nextElementSibling.innerText);
 btn.innerText="✔"; setTimeout(()=>btn.innerText="Copy",800);
}

async function send(){
 let t=msg.value; if(!t)return;
 chat.innerHTML+=`<div class="bubble user">${t}</div>`;
 msg.value="";
 let r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},
 body:JSON.stringify({message:t})});
 let j=await r.json();
 chat.innerHTML+=j.html;
 chat.scrollTop=chat.scrollHeight;
 speak(j.speak);
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    user = request.json["message"].lower()

    # 🔥 CUSTOM COMMANDS
    if "open youtube" in user:
        return jsonify({
          "html":'<div class="bubble bot">Opening YouTube…</div><script>window.open("https://youtube.com","_blank")</script>',
          "speak":"Opening YouTube"
        })
    if "google" in user and "search" in user:
        q=user.replace("google","").replace("search","")
        return jsonify({
          "html":f'<div class="bubble bot">Searching Google…</div><script>window.open("https://www.google.com/search?q={q}","_blank")</script>',
          "speak":"Searching on Google"
        })

    for q in MAKER_QUESTIONS:
        if q in user:
            return jsonify({"html":'<div class="bubble bot">Ehsaan is my maker.</div>',
                            "speak":"Ehsaan is my maker"})

    chat_memory.append({"role":"user","content":user})
    chat_memory[:] = chat_memory[-6:]

    res = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role":"system","content":"You are EHSAAN.BOT. Your maker is Ehsaan."}]+chat_memory
    )

    raw=res.choices[0].message.content
    blocks=re.split("```",raw)
    html=""
    for i,b in enumerate(blocks):
        if i%2:
            html+=f'<div class="bubble bot"><button class="copy" onclick="copy(this)">Copy</button><pre>{b}</pre></div>'
        else:
            if b.strip():
                html+=f'<div class="bubble bot">{b.replace("\\n","<br>")}</div>'

    chat_memory.append({"role":"assistant","content":raw})
    return jsonify({"html":html,"speak":raw})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
