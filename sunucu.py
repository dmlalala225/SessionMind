from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import importlib.util
import os
import sys
import webbrowser

if getattr(sys, 'frozen', False):
    UYGULAMA_DIZINI = os.path.dirname(sys.executable)
else:
    UYGULAMA_DIZINI = os.path.dirname(os.path.abspath(__file__))

ENV_YOLU = os.path.join(UYGULAMA_DIZINI, ".env")

app = FastAPI()

def kaynak_yolu(goreli_yol):
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, goreli_yol)

spec = importlib.util.spec_from_file_location("ajan_motoru", kaynak_yolu("ajan-motoru.py"))
ajan_motoru = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ajan_motoru)

BULUT_MODU = (os.name != "nt") or (os.environ.get("DEMO_MODU") == "1")

DEMO_BAGLAM = {
    "dosyalar": [
        {
            "ad": "SessionMind_Demo_Day_Sunum.pptx",
            "dosya_adi": "SessionMind_Demo_Day_Sunum.pptx",
            "yol": "C:/Users/Kullanici/Desktop/Anadolu_YZ_Akademisi/SessionMind_Demo_Day_Sunum.pptx",
            "son_erisim": "Bugün 11:42",
            "icerik_ozeti": "Anadolu Üniversitesi Yapay Zeka Akademisi Demo Day sunum taslağı. Mimari şema, problem tanımı ve canlı demo akışı düzenleniyor."
        },
        {
            "ad": "ajan-motoru.py",
            "dosya_adi": "ajan-motoru.py",
            "yol": "C:/Users/Kullanici/Desktop/SessionMind/ajan-motoru.py",
            "son_erisim": "Bugün 11:30",
            "icerik_ozeti": "Gemini SDK ile bağlam birleştirme ve eylem planı üreten ana Python modülü."
        },
        {
            "ad": "Proje_Performans_Metrikleri.xlsx",
            "dosya_adi": "Proje_Performans_Metrikleri.xlsx",
            "yol": "C:/Users/Kullanici/Documents/Calismalar/Proje_Performans_Metrikleri.xlsx",
            "son_erisim": "Dün 22:15",
            "icerik_ozeti": "Bağlam geri yükleme süresi ve token maliyet optimizasyonu analiz tablosu."
        }
    ],
    "sekmeler": [
        {
            "baslik": "Google Gemini API Documentation — Structured Outputs",
            "url": "https://ai.google.dev/gemini-api/docs/structured-output",
            "zaman": "11:40"
        },
        {
            "baslik": "FastAPI Deployment & Uvicorn Production Guide",
            "url": "https://fastapi.tiangolo.com/deployment/",
            "zaman": "11:25"
        },
        {
            "baslik": "Anadolu Üniversitesi Yapay Zeka Akademisi — Demo Day Takvimi",
            "url": "https://akademi.anadolu.edu.tr/demo-day",
            "zaman": "11:10"
        }
    ]
}

son_baglam = {"dosyalar": [], "sekmeler": []}

class AyarModeli(BaseModel):
    api_key: str

@app.get("/", response_class=HTMLResponse)
def ana_sayfa():
    with open(kaynak_yolu("index.html"), "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/ayarlar")
def ayar_durumu():
    mevcut = ajan_motoru.api_anahtari_getir()
    return {"tanimli": bool(mevcut)}

@app.post("/api/ayarlar")
def ayar_kaydet(veri: AyarModeli):
    ajan_motoru.api_anahtari_kaydet(veri.api_key)
    return {"durum": "kaydedildi"}

@app.get("/api/baglam")
def baglam_getir():
    global son_baglam
    if BULUT_MODU:
        son_baglam = DEMO_BAGLAM
    else:
        son_baglam = ajan_motoru.calisma_baglamini_topla()
    return son_baglam

@app.get("/api/brifing")
@app.post("/api/brifing")
def brifing_getir():
    global son_baglam
    if not son_baglam["dosyalar"] and not son_baglam["sekmeler"]:
        son_baglam = DEMO_BAGLAM if BULUT_MODU else ajan_motoru.calisma_baglamini_topla()
    metin = ajan_motoru.ai_brifing_uret(son_baglam)
    return {"brifing": metin}

@app.post("/api/geri-yukle")
def ortam_geri_yukle():
    if BULUT_MODU:
        return {"durum": "demo_simule_edildi"}
    for d in son_baglam.get("dosyalar", [])[:3]:
        yol = d.get("yol")
        if yol and os.path.exists(yol):
            os.startfile(yol)
    return {"durum": "ok"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    host = "0.0.0.0" if BULUT_MODU else "127.0.0.1"
    if not BULUT_MODU:
        webbrowser.open(f"http://127.0.0.1:{port}")
    uvicorn.run(app, host=host, port=port, log_config=None)