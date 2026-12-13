import os
import sys
import json
import webbrowser
import importlib.util
from dotenv import load_dotenv
from google import genai

load_dotenv()

def kaynak_yolu(goreli_yol):
    """PyInstaller .exe icindeki ve normal klasordeki dosya yollarini cozer."""
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, goreli_yol)

def ayar_dosyasi_yolu():
    """Kullanicinin API anahtarini kendi bilgisayarinda kalici saklayacagi yol."""
    klasor = os.path.join(os.path.expanduser("~"), ".sessionmind")
    os.makedirs(klasor, exist_ok=True)
    return os.path.join(klasor, "ayarlar.json")

def api_anahtari_getir():
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    yol = ayar_dosyasi_yolu()
    if os.path.exists(yol):
        try:
            with open(yol, "r", encoding="utf-8") as f:
                veri = json.load(f)
                if veri.get("GEMINI_API_KEY"):
                    return veri["GEMINI_API_KEY"].strip()
        except Exception:
            pass
    return ""

def api_anahtari_kaydet(yeni_anahtar):
    yol = ayar_dosyasi_yolu()
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"GEMINI_API_KEY": yeni_anahtar.strip()}, f)

def modul_yukle(modul_adi, dosya_adi):
    try:
        tam_yol = kaynak_yolu(dosya_adi)
        spec = importlib.util.spec_from_file_location(modul_adi, tam_yol)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul
    except Exception:
        return None

dosya_okuyucu = modul_yukle("test_okuyucu", "test-okuyucu.py")
tarayici_okuyucu = modul_yukle("tarayici_okuyucu", "tarayici-okuyucu.py")
icerik_cikarici = modul_yukle("icerik_cikarici", "icerik-cikarici.py")

def calisma_baglamini_topla(dosya_sayisi=4, sekme_sayisi=6):
    if not (dosya_okuyucu and tarayici_okuyucu and icerik_cikarici):
        return {"dosyalar": [], "sekmeler": []}
        
    dosyalar = dosya_okuyucu.son_dosyalari_getir(dosya_sayisi)
    sekmeler = tarayici_okuyucu.son_sekmeleri_getir(sekme_sayisi)
    
    for d in dosyalar:
        d["icerik_ozeti"] = icerik_cikarici.dosya_icerigi_oku(d["yol"], max_karakter=1000)
        
    return {
        "dosyalar": dosyalar,
        "sekmeler": sekmeler
    }

def ai_brifing_uret(baglam):
    api_anahtari = api_anahtari_getir()
    if not api_anahtari:
        return "API anahtarı bulunamadı. Lütfen ortam değişkenlerine GEMINI_API_KEY ekleyin."
        
    istemci = genai.Client(api_key=api_anahtari)
    
    veri_metni = "SON AÇILAN DOSYALAR VE İÇERİKLERİ:\n"
    for d in baglam.get("dosyalar", []):
        ad = d.get("dosya_adi") or d.get("ad", "Dosya")
        erisim = d.get("son_erisim", "Az önce")
        ozet = d.get("icerik_ozeti") or d.get("ozet", "")
        veri_metni += f"- Dosya: {ad} ({erisim})\n  İçerik Kesiti: {ozet[:400]}\n"
        
    veri_metni += "\nSON ZİYARET EDİLEN TARAYICI SEKMELERİ:\n"
    for s in baglam.get("sekmeler", []):
        zaman = s.get("zaman", "Bugün")
        baslik = s.get("baslik", "Sekme")
        url = s.get("url", "")
        veri_metni += f"- [{zaman}] {baslik} ({url})\n"

    prompt = f"""
Sen SessionMind adında akıllı bir masaüstü çalışma ajanısın. 
Kullanıcı yarım bıraktığı çalışmasına geri döndü. Aşağıdaki son dosya ve tarayıcı verilerini analiz ederek ona kısa, net ve motive edici bir Türkçe başlangıç brifingi ver.

Kurallar:
1. Dosyalar ve sekmeler arasındaki anlamsal bağı kur (örneğin bir ders mi çalışıyordu, kod mu yazıyordu, araştırma mı yapıyordu?).
2. Cevabını şu 3 net başlık altında kısa maddelerle sun:
  - **En Son Ne Yapıyordun?** (2 cümle)
  - **Nerede Kaldın?** (Dosya ve sekme detayına göre somut nokta)
  - **Sıradaki Önerilen Adım:** (Tek net aksiyon)

Veriler:
{veri_metni}
"""
    
    yanit = istemci.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return yanit.text