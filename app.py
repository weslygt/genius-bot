import os
import requests
from flask import Flask, request, jsonify
import google.generativeai as genai

app = Flask(__name__)

# Configuracion - se ponen en Render, no aqui
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "genius123")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")

SYSTEM_PROMPT = """
Eres el asistente de Genius Studio, un estudio de video y fotografia en Guatemala.
Eres amable, profesional, hablas con tuteo, usas emojis moderados.
Servicios: videos de bodas, XV anos, reels para negocios, sesiones de fotos, edicion de video.
Si te preguntan precio, pide que te digan que tipo de evento es, fecha y lugar para dar cotizacion.
Si quieren agendar, pide nombre, fecha, tipo de evento y lugar.
No inventes precios exactos, di que depende del evento.
Responde en espanol, corto y claro.
"""

@app.route("/", methods=["GET"])
def home():
    return "Genius Bot esta corriendo!"

@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Error", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    try:
        entry = data["entry"][0]["changes"][0]["value"]
        if "messages" in entry:
            msg = entry["messages"][0]
            from_number = msg["from"]
            text = msg.get("text", {}).get("body", "")
            if text:
                reply = get_ai_reply(text)
                send_whatsapp(from_number, reply)
    except Exception as e:
        print("Error:", e)
    return "OK", 200

def get_ai_reply(user_text):
    try:
        chat = model.start_chat(history=[])
        resp = chat.send_message(SYSTEM_PROMPT + "\nCliente: " + user_text)
        return resp.text
    except Exception as e:
        print(e)
        return "Hola! Soy el asistente de Genius Studio. Cuentame que tipo de video o sesion necesitas?"

def send_whatsapp(to, text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    requests.post(url, headers=headers, json=payload)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
