#!/usr/bin/env python3
# Creación y desarrollo: Dylan Isaac Mancilla López
"""Genera las voces del copiloto: assets/audio/voz/<CLAVE>.ogg para cada clave
de i18n/textos.csv (columna "es").

Motores (el juego solo lleva los .ogg; nunca usa internet):
- elevenlabs (por defecto, la voz actual): ver abajo.
- piper: voz neuronal en español de México. Se instala una vez,
  fuera del repo (ver PIPER_HOME):
      python3 -m venv ~/.local/share/rutakids-piper/venv
      ~/.local/share/rutakids-piper/venv/bin/pip install piper-tts
  y las voces (.onnx + .onnx.json) de huggingface.co/rhasspy/piper-voices van en
  ~/.local/share/rutakids-piper/voices/. Voz por defecto: es_MX-claude-high
  (Apache-2.0); alternativa es_MX-ald-medium (Unlicense).
- espeak: la voz provisional robótica de antes (espeak-ng).
- elevenlabs: voz de ElevenLabs (la única que usa internet, solo al generar; el
  juego sigue llevando los .ogg). La clave va en la variable de entorno
  ELEVENLABS_API_KEY o en .env en la raíz (npx -y @elevenlabs/cli@latest onboard
  init la deja ahí; está en .gitignore), nunca en el código. --voice es el ID de la voz (ver
  --list-voices). Cada pasada completa gasta ~6,300 créditos (1 por carácter).
Cada motor es una función `motor(texto, wav_salida, voz)` registrada en ENGINES.

Solo regenera las claves cuyo texto (o motor/voz) cambió desde la última vez:
guarda un hash por clave en tools/voz_manifest.json (fuera de res:// a propósito
para que no se exporte con el juego).

Uso:
    python3 tools/gen_voces.py                      # las que cambiaron
    python3 tools/gen_voces.py --key FALTA_ALTO     # solo esa clave (forzada)
    python3 tools/gen_voces.py --force              # todas
    python3 tools/gen_voces.py --prune              # borra .ogg de claves que ya no existen
    python3 tools/gen_voces.py --engine piper
    python3 tools/gen_voces.py --engine espeak --voice es-419+f3
    python3 tools/gen_voces.py --engine piper --voice es_MX-ald-medium --out /tmp/prueba --key FALTA_ALTO
    python3 tools/gen_voces.py --engine elevenlabs --list-voices
    python3 tools/gen_voces.py --engine elevenlabs --voice <ID> --out /tmp/prueba --key BIENVENIDA
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "i18n" / "textos.csv"
OUT_DIR = ROOT / "assets" / "audio" / "voz"
MANIFEST = Path(__file__).resolve().parent / "voz_manifest.json"
LANG_COLUMN = "es"

# Salida: mono, 24 kHz, Vorbis de baja calidad (voz sintética, basta y pesa poco).
OUT_RATE = 24000
OGG_QUALITY = "1"

# Ajustes de la voz provisional. es-419 = español de Latinoamérica (alias es-mx).
ESPEAK_VOICE = "es-419+f3"   # variante femenina, más suave
ESPEAK_SPEED = 140           # palabras por minuto (lento y claro para peques)
ESPEAK_PITCH = 62            # 0-99, un poco más agudo y amigable
ESPEAK_GAP = 2               # pausa extra entre palabras (en 10 ms)

# Piper: dónde está instalado y cómo habla. length_scale > 1 = más lento (para peques).
PIPER_HOME = Path(os.environ.get("RUTAKIDS_PIPER", Path.home() / ".local/share/rutakids-piper"))
PIPER_VOICE = "es_MX-claude-high"
PIPER_LENGTH = 1.12
PIPER_NOISE = 0.6
PIPER_NOISE_W = 0.8
PIPER_SENTENCE_SILENCE = 0.25

# ElevenLabs: modelo y ajustes. Estabilidad media = suena natural pero parejo
# entre las 174 frases; style 0 evita sobreactuación.
ELEVEN_MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_v4")
ELEVEN_SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0,
                   "use_speaker_boost": True, "speed": 0.95}
ELEVEN_API = "https://api.elevenlabs.io/v1"
# Voz del copiloto: "Gaby - Cute & Shy" (latinoamericana, joven), librería de ElevenLabs.
ELEVEN_VOICE = "n4GNpJP6Y2Nd09pDtetA"

# Palabras que el TTS lee mal: se reemplazan solo para hablar, no en pantalla.
PRONUNCIATION = {
    r"\bRutaKids\b": "Ruta Kids",
    r"\bbicis\b": "bicicletas",
    r"\bbici\b": "bicicleta",
}


def speakable(text: str, keep_marks: bool = False) -> str:
    """Limpia el texto de pantalla para el TTS: puntuación rara, símbolos, alias.
    keep_marks deja ¡ y ¿ (a ElevenLabs le ayudan a entonar)."""
    s = text.strip()
    s = s.replace("·", ",").replace("…", ".").replace("...", ".")
    s = s.replace("—", ",").replace("–", ",").replace("+", " más ")
    # ¡ y ¿ no se pronuncian; espeak los acepta, pero quitarlos evita pausas raras.
    if not keep_marks:
        s = s.replace("¡", "").replace("¿", "")
    for pat, rep in PRONUNCIATION.items():
        s = re.sub(pat, rep, s)
    s = re.sub(r"\s+", " ", s).strip()
    # Una etiqueta suelta ("Jugar") suena mejor con punto final (entonación cerrada).
    if s and s[-1] not in ".!?:,":
        s += "."
    return s


# --- Motores ------------------------------------------------------------------

def engine_espeak(text: str, wav_out: Path, voice: str) -> None:
    subprocess.run(
        ["espeak-ng", "-v", voice, "-s", str(ESPEAK_SPEED), "-p", str(ESPEAK_PITCH),
         "-g", str(ESPEAK_GAP), "-w", str(wav_out), text],
        check=True,
    )


def engine_piper(text: str, wav_out: Path, voice: str) -> None:
    model = Path(voice) if voice.endswith(".onnx") else PIPER_HOME / "voices" / f"{voice}.onnx"
    exe = PIPER_HOME / "venv" / "bin" / "piper"
    if not exe.exists() or not model.exists():
        sys.exit(f"Falta Piper ({exe}) o la voz ({model}); ver el inicio de este archivo.")
    subprocess.run(
        [str(exe), "-m", str(model), "-f", str(wav_out), "--length-scale", str(PIPER_LENGTH),
         "--noise-scale", str(PIPER_NOISE), "--noise-w-scale", str(PIPER_NOISE_W),
         "--sentence-silence", str(PIPER_SENTENCE_SILENCE)],
        input=text.encode("utf-8"), check=True, capture_output=True,
    )


def _load_env_file() -> None:
    """Lee .env de la raíz del repo (lo crea `npx @elevenlabs/cli onboard init`, está
    en .gitignore y fuera de la exportación). No pisa variables ya definidas."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.removeprefix("export ").strip(), value.strip().strip("\"'"))


def _eleven_key() -> str:
    _load_env_file()
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        sys.exit("Falta ELEVENLABS_API_KEY (export ELEVENLABS_API_KEY=... en tu terminal).")
    return key


def _eleven_request(path: str, body: dict | None = None) -> bytes:
    req = urllib.request.Request(
        ELEVEN_API + path, data=json.dumps(body).encode() if body is not None else None,
        headers={"xi-api-key": _eleven_key(), "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 4:
                time.sleep(2 ** attempt * 2)
                continue
            sys.exit(f"ElevenLabs respondió {e.code}: {e.read().decode(errors='replace')[:300]}")
    raise AssertionError


def engine_elevenlabs(text: str, wav_out: Path, voice: str) -> None:
    if not voice:
        sys.exit("ElevenLabs necesita --voice <ID> (ver --list-voices).")
    mp3 = _eleven_request(f"/text-to-speech/{voice}?output_format=mp3_44100_128", {
        "text": text, "model_id": ELEVEN_MODEL, "voice_settings": ELEVEN_SETTINGS})
    tmp = wav_out.with_suffix(".mp3")
    tmp.write_bytes(mp3)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), str(wav_out)], check=True)
    tmp.unlink()


def list_eleven_voices() -> None:
    data = json.loads(_eleven_request("/voices"))
    for v in data.get("voices", []):
        labels = ", ".join(f"{k}={val}" for k, val in (v.get("labels") or {}).items())
        print(f"{v['voice_id']}  {v['name']}  ({labels})")


ENGINES = {
    # nombre: (función, voz por defecto)
    "piper": (engine_piper, PIPER_VOICE),
    "espeak": (engine_espeak, ESPEAK_VOICE),
    "elevenlabs": (engine_elevenlabs, os.environ.get("ELEVENLABS_VOICE", ELEVEN_VOICE)),
}


# --- Proceso ------------------------------------------------------------------

# Claves que no llevan voz: los créditos (nombres y licencias) solo se leen en pantalla.
NO_VOICE_PREFIXES = ("CREDITOS_", "GARAJE_", "VEHICULO_")


def read_texts() -> dict[str, str]:
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        return {r["keys"].strip(): r[LANG_COLUMN] for r in rows
                if r.get("keys", "").strip() and not r["keys"].strip().startswith(NO_VOICE_PREFIXES)}


def fingerprint(text: str, engine: str, voice: str) -> str:
    if engine == "elevenlabs":
        tuning = f"{ELEVEN_MODEL}|{sorted(ELEVEN_SETTINGS.items())}"
    elif engine == "piper":
        tuning = f"{PIPER_LENGTH}|{PIPER_NOISE}|{PIPER_NOISE_W}|{PIPER_SENTENCE_SILENCE}"
    else:
        tuning = f"{ESPEAK_SPEED}|{ESPEAK_PITCH}|{ESPEAK_GAP}"
    settings = f"{engine}|{voice}|{tuning}|{OUT_RATE}|{OGG_QUALITY}"
    spoken = speakable(text, keep_marks=engine == "elevenlabs")
    return hashlib.sha1(f"{settings}\n{spoken}".encode()).hexdigest()[:16]


def wav_to_ogg(wav: Path, ogg: Path) -> None:
    # Quita silencio al inicio, sube el volumen a un pico parejo y codifica en mono.
    filters = ("silenceremove=start_periods=1:start_threshold=-50dB,"
               "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
               "highpass=f=90,loudnorm=I=-18:TP=-2:LRA=11,"
               f"aresample={OUT_RATE},apad=pad_dur=0.12")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", filters, "-ac", "1",
         "-ar", str(OUT_RATE), "-c:a", "libvorbis", "-q:a", OGG_QUALITY,
         "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(ogg)],
        check=True,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", default="elevenlabs", choices=sorted(ENGINES))
    ap.add_argument("--out", default=None, help="carpeta de salida para probar voces (no toca el juego ni el manifiesto)")
    ap.add_argument("--voice", default=None, help="voz del motor (por defecto la del motor)")
    ap.add_argument("--key", action="append", default=[], help="genera solo esta clave (se puede repetir)")
    ap.add_argument("--force", action="store_true", help="regenera aunque el texto no haya cambiado")
    ap.add_argument("--prune", action="store_true", help="borra .ogg de claves que ya no están en el CSV")
    ap.add_argument("--list-voices", action="store_true", help="lista las voces de tu cuenta de ElevenLabs")
    args = ap.parse_args()
    if args.list_voices:
        list_eleven_voices()
        return 0

    func, default_voice = ENGINES[args.engine]
    voice = args.voice or default_voice
    texts = read_texts()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}

    keys = args.key or list(texts)
    missing = [k for k in keys if k not in texts]
    if missing:
        print("Claves que no están en textos.csv:", ", ".join(missing))
        return 1
    force = args.force or bool(args.key)

    out_dir = Path(args.out) if args.out else OUT_DIR
    trial = args.out is not None
    out_dir.mkdir(parents=True, exist_ok=True)
    made = skipped = 0
    with tempfile.TemporaryDirectory() as tmp:
        for key in keys:
            fp = fingerprint(texts[key], args.engine, voice)
            ogg = out_dir / f"{key}.ogg"
            if not trial and not force and manifest.get(key) == fp and ogg.exists():
                skipped += 1
                continue
            wav = Path(tmp) / f"{key}.wav"
            spoken = speakable(texts[key], keep_marks=args.engine == "elevenlabs")
            func(spoken, wav, voice)
            wav_to_ogg(wav, ogg)
            if not trial:
                manifest[key] = fp
            made += 1
            print(f"  {key}: {spoken}")

    if trial:
        print(f"Prueba: {made} voces en {out_dir} ({voice}, {args.engine}).")
        return 0

    if args.prune:
        for ogg in OUT_DIR.glob("*.ogg"):
            if ogg.stem not in texts:
                ogg.unlink()
                Path(str(ogg) + ".import").unlink(missing_ok=True)
                manifest.pop(ogg.stem, None)
                print(f"  borrada {ogg.name}")

    MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    total = sum(p.stat().st_size for p in OUT_DIR.glob("*.ogg"))
    print(f"Generadas {made}, sin cambios {skipped}. Carpeta voz: "
          f"{len(list(OUT_DIR.glob('*.ogg')))} archivos, {total / 1024 / 1024:.2f} MB ({voice}, {args.engine}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
