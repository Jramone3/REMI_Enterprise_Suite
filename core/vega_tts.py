import os
import shutil
from gtts import gTTS

def speak(text: str, lang: str = "es"):
    """Sintetiza la voz oficial de REMI usando gTTS y la reproduce localmente."""
    clean_text = text.replace('"', '').replace("'", "").replace('\n', ' ')
    if not clean_text:
        return False
        
    os.makedirs("/tmp/remi_audio", exist_ok=True)
    audio_path = "/tmp/remi_audio/vega_output.mp3"
    
    try:
        tts = gTTS(text=clean_text, lang=lang, slow=False)
        tts.save(audio_path)
        
        # Reproductor multimedia disponible en el sistema
        player = shutil.which("ffplay") or shutil.which("mpg123") or shutil.which("paplay") or shutil.which("aplay")
        if player:
            if player.endswith("ffplay"):
                os.system(f"{player} -nodisp -autoexit {audio_path} >/dev/null 2>&1 &")
            elif player.endswith("mpg123") or player.endswith("paplay"):
                os.system(f"{player} {audio_path} >/dev/null 2>&1 &")
            return True
    except Exception as e:
        print(f"[!] Error generando audio con gTTS: {e}")
        
    return False

if __name__ == "__main__":
    import sys
    msg = sys.argv[1] if len(sys.argv) > 1 else "Saludos Custodio. Sistema de voz en línea activado."
    speak(msg)
