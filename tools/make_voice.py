"""Make the spoken prompts in src/sounds/ using the macOS voice.

Run on a Mac from the project root:  python3 tools/make_voice.py [voice]

Each phrase is spoken with `say`, converted to 16 kHz, trimmed of silence,
made as loud as possible and saved as a 16-bit stereo WAV, which the board
can send to its audio chip without any processing.

To use a real recording instead, replace the WAV files with your own in the
same format (16-bit PCM; any sample rate up to 22050 Hz, mono or stereo
source is fine if you pass it through convert()).
"""
import array
import pathlib
import subprocess
import sys
import tempfile
import wave

PHRASES = {"flags_up": "Flags up!"}
RATE = 16000
PEAK = 0.9  # of full scale
OUT = pathlib.Path(__file__).resolve().parent.parent / "src" / "sounds"


def convert(source, dest):
    """Any audio file macOS can read -> trimmed, normalised stereo WAV."""
    with tempfile.TemporaryDirectory() as tmp:
        mono = pathlib.Path(tmp) / "mono.wav"
        subprocess.run(
            ["afconvert", "-f", "WAVE", "-d", "LEI16@%d" % RATE, "-c", "1", str(source), str(mono)], check=True
        )
        with wave.open(str(mono)) as w:
            samples = array.array("h", w.readframes(w.getnframes()))
    peak = max(abs(s) for s in samples)
    threshold = peak * 0.02
    loud = [i for i, s in enumerate(samples) if abs(s) > threshold]
    pad = RATE // 100  # keep 10 ms either side
    samples = samples[max(loud[0] - pad, 0) : loud[-1] + pad]
    gain = 32767 * PEAK / peak
    stereo = array.array("h")
    for s in samples:
        v = int(s * gain)
        stereo.append(v)
        stereo.append(v)
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(stereo.tobytes())
    return len(samples) / RATE


def main():
    voice = sys.argv[1] if len(sys.argv) > 1 else "Daniel"
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in PHRASES.items():
            spoken = pathlib.Path(tmp) / (name + ".aiff")
            subprocess.run(["say", "-v", voice, "-o", str(spoken), text], check=True)
            dest = OUT / (name + ".wav")
            seconds = convert(spoken, dest)
            print("%s: %.2f s, %d KB" % (dest.name, seconds, dest.stat().st_size // 1024))


if __name__ == "__main__":
    main()
