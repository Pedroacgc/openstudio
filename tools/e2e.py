#!/usr/bin/env python3
"""Runs the built studio (build/openstudio) from the outside: pairing, commands, crash recovery, full disk.
Uses the simulated input unless `--device IN OUT` names devices that are safe to open.
`--soak SECONDS` instead opens the window and works everything at once for that long (`--no-window` leaves the window out).
Everything it writes goes to a temporary folder."""
from concurrent.futures import ThreadPoolExecutor
import base64, hashlib, json, math, os, pathlib, random, re, shutil, signal, socket, struct, subprocess, sys, tempfile, time, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = pathlib.Path(os.environ.get("BDAW_BIN", ROOT / "build/openstudio"))
fails = []

def check(name, ok, detail=""):
    print(("PASA  " if ok else "FALLA ") + name + (f"  [{detail}]" if detail != "" else ""), flush=True)
    if not ok: fails.append(name)

class Studio:
    host = "127.0.0.1"
    def __init__(self, folder, *extra, window=False):
        with socket.socket() as free: free.bind(("127.0.0.1", 0)); self.port = free.getsockname()[1]
        self.id = 0
        self.p = subprocess.Popen([BIN, folder, *([] if window else ["--headless"]), "--port", str(self.port), *extra], stdout=subprocess.PIPE, text=True)
        self.lines = []
        while True:
            line = self.p.stdout.readline()
            if not line: raise SystemExit(f"no arrancó: {self.lines}")
            self.lines.append(line.strip())
            m = re.search(r"#([0-9a-f]+)", line)
            if m: self.code = m.group(1); break
    def post(self, code, origin=None):
        r = urllib.request.Request(f"http://{self.host}:{self.port}/pair", json.dumps({"code": code}).encode(), {"Origin": origin or f"http://{self.host}:{self.port}"})
        try:
            with urllib.request.urlopen(r) as a: return a.status, a.headers.get("Set-Cookie", "")
        except urllib.error.HTTPError as e: return e.code, ""
    def pair(self):
        status, cookie = self.post(self.code)
        self.cookie = cookie.split(";")[0]
        return status, cookie
    def ws(self, origin=None, cookie=None):
        s = socket.create_connection((self.host, self.port)); s.settimeout(5)
        key = base64.b64encode(os.urandom(16)).decode()
        s.sendall((f"GET /ws HTTP/1.1\r\nHost: {self.host}:{self.port}\r\nOrigin: {origin or f'http://{self.host}:{self.port}'}\r\nUpgrade: websocket\r\n"
                   f"Connection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {key}\r\nCookie: {self.cookie if cookie is None else cookie}\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            d = s.recv(4096)
            if not d: break
            head += d
        self.rx = head.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in head else b""
        self.s = s
        return int(head.split()[1])
    def send(self, o):
        b, m = json.dumps(o).encode(), os.urandom(4)
        n = bytes([0x81, 0x80 | len(b)]) if len(b) < 126 else bytes([0x81, 0xFE]) + struct.pack(">H", len(b))
        self.s.sendall(n + m + bytes(c ^ m[i % 4] for i, c in enumerate(b)))
    def frame(self):
        def need(n):
            while len(self.rx) < n:
                d = self.s.recv(65536)
                if not d: raise ConnectionError
                self.rx += d
        need(2); n, at = self.rx[1] & 127, 2
        if n == 126: need(4); n, at = struct.unpack(">H", self.rx[2:4])[0], 4
        elif n == 127: need(10); n, at = struct.unpack(">Q", self.rx[2:10])[0], 10
        need(at + n); op, body = self.rx[0] & 15, self.rx[at:at + n]; self.rx = self.rx[at + n:]
        return op, body
    def until(self, kind, test=lambda m: True, seconds=5):
        end = time.time() + seconds
        while time.time() < end:
            op, b = self.frame()
            if op == 1:
                m = json.loads(b)
                if m["kind"] == "session": self.session = m
                if m["kind"] == kind and test(m): return m
        raise TimeoutError(kind)
    def do(self, name, **args):
        # Only the test of the count waits for one.
        if name == "record_start" and not args.pop("counted", False): self.do("count_set", beats=0)
        self.send({"kind": "ping", "t": 0}); now = self.until("pong")["now_ms"]
        self.id += 1; rid = f"e2e-{self.id}-{time.time_ns()}"
        self.send({"kind": "do", "at_ms": now, "req": {"request_id": rid, "operations": [{"name": name, "arguments": args}]}})
        return self.until("reply", lambda m: m["reply"]["request_id"] == rid)["reply"]
    def kill(self): self.p.send_signal(signal.SIGKILL); self.p.wait()

def samples(path):
    b = path.read_bytes()
    return struct.unpack(f"<{(len(b) - 58) // 4}f", b[58:58 + (len(b) - 58) // 4 * 4]), struct.unpack("<I", b[54:58])[0] // 4

def is_tone(xs, k, rate=48000):
    """Largest error against the simulated source, after finding where in it the take began."""
    best = 9.0
    for s0 in range(0, 20 * rate, 128):
        e = max(abs(xs[i] - 0.35 * (0.6 + 0.4 * math.sin(2 * math.pi * ((s0 + i) % (2 * rate)) / (2 * rate) + k - 1)) * math.sin(2 * math.pi * (((s0 + i) * 220 * k) % rate) / rate)) for i in (5, 77, 1003))
        if e < 1e-4:
            e = max(abs(xs[i] - 0.35 * (0.6 + 0.4 * math.sin(2 * math.pi * ((s0 + i) % (2 * rate)) / (2 * rate) + k - 1)) * math.sin(2 * math.pi * (((s0 + i) * 220 * k) % rate) / rate)) for i in range(0, len(xs), 7))
            best = min(best, e)
            if best < 1e-4: break
    return best

tmp = pathlib.Path(tempfile.mkdtemp(prefix="bdaw-e2e-")); os.environ["BDAW_HOME"] = str(tmp / "casa")
image = None
extra = ["--sim"]
if "--device" in sys.argv:
    k = sys.argv.index("--device"); extra = ["--in", sys.argv[k + 1], "--out", sys.argv[k + 2]]
sim = extra == ["--sim"]
print("Entrada:", "SIMULADA" if sim else "dispositivos " + extra[1] + " y " + extra[3])
def flow():
    s = Studio(tmp / "uno", *extra)
    check("código equivocado se rechaza", s.post("0" * 16)[0] == 403)
    check("origen ajeno no puede vincular", s.post(s.code, "http://evil.example")[0] == 403)
    status, cookie = s.pair()
    check("el código vincula", status == 204 and "HttpOnly" in cookie and "SameSite=Strict" in cookie)
    check("el código sirve una sola vez", s.post(s.code)[0] == 403)
    check("sin cookie no hay control", s.ws(cookie="") == 401)
    check("origen ajeno no abre el canal", s.ws(origin="http://evil.example") == 403)
    check("dispositivo vinculado entra", s.ws() == 101)
    s.until("session")
    r = s.do("record_start"); t0 = time.time()
    check("empieza a grabar", r["ok"] and r["take"] == 1)
    s.s.close(); time.sleep(2.3); ran = time.time() - t0
    s.kill()
    print(f"      kill -9 a los {ran:.2f} s, con el celular ya desconectado")
    wav = tmp / "uno/audio/toma-1-voz.wav"
    s = Studio(tmp / "uno", *extra); s.pair(); s.ws(); s.until("session")
    xs, said = samples(wav); got = len(xs) / 48000
    check("la toma vuelve tras el cierre abrupto", any("recuperada" in n for n in s.lines) and s.session["takes"] == 1, f"{got:.2f} s de {ran:.2f} s")
    check("se pierde como máximo medio segundo", ran - got < 0.5, f"{(ran - got) * 1000:.0f} ms")
    check("el encabezado coincide con los datos", said == len(xs))
    if sim: e = is_tone(xs, 1); check("cada muestra recuperada es la correcta", e < 1e-4, f"error máximo {e:.1e}")
    r = s.do("record_start"); check("la toma nueva no pisa la anterior", r["take"] == 2); time.sleep(0.6)
    check("detener una toma equivocada no hace nada", not s.do("record_stop", take=1)["ok"])
    check("detiene la toma correcta", s.do("record_stop", take=2)["ok"]); time.sleep(0.6)
    s.do("fader_set", targets=["voz"], db=-6); time.sleep(0.3); s.kill()
    path = tmp / "uno/session.json"; good = path.read_text(); path.write_text(good[:200])
    s = Studio(tmp / "uno", *extra); s.pair(); s.ws(); s.until("session")
    check("sesión dañada: abre la copia anterior y avisa", any("dañado" in n for n in s.lines) and s.session["takes"] == 2)
    s.kill()
    check("sesión dañada: se conserva aparte y la copia buena no se pisa", (tmp / "uno/session.json.danado-1").read_text() == good[:200] and json.loads((tmp / "uno/session.anterior.json").read_text())["next_take"] == 3)
    wav.rename(tmp / "movido.wav")
    s = Studio(tmp / "uno", *extra); s.pair(); s.ws(); s.until("session")
    check("archivo faltante: abre y dice cuál falta", any("toma-1-voz.wav" in n for n in s.lines)); s.kill()

def device_cut():
    """The input loses 480 frames in the middle of a take."""
    s = Studio(tmp / "corte", "--sim", "--sim-hole", "1500"); s.pair(); s.ws(); s.until("session"); s.do("record_start"); time.sleep(3)
    s.do("record_stop", take=1); m = s.until("session", lambda m: m["notes"], 4)
    s.do("fx_set", targets=["hall"], fx="reverb", on=False); s.do("play_set", on=False); s.do("monitor_set", targets=["voz", "guitarra"], on=False); s.do("mute_set", targets=["voz"], on=True)
    s.do("locate", pos=0); time.sleep(0.3); s.send({"kind": "listen", "source": "master"}); s.do("play_set", on=True); heard = []
    while len(heard) < 24000:
        op, b = s.frame()
        if op == 2 and b[0] == 1: heard += struct.unpack(f"<{(len(b) - 16) // 4}f", b[16:])[::2]
    s.kill()
    log = json.loads((tmp / "corte/audio/toma-1.json").read_text()); xs, _ = samples(tmp / "corte/audio/toma-1-guitarra.wav")
    check("corte de entrada: queda anotado y avisado", [g["frames"] for g in log["gaps"]] == [480] and "se perdió entrada" in " ".join(m["notes"]), str(log["gaps"]))
    i, j = (next(k for k, x in enumerate(v) if abs(x) > 1e-5) for v in (heard, xs)); n = min(len(heard) - i, 12000) - 200
    # Every region comes in over 2 ms, so its first samples are too quiet to line up by: search from after them.
    far = lambda lag, step: max(abs(heard[i + k] - xs[j + k + lag] * math.sqrt(0.5)) for k in range(300, n, step))
    lag = min(range(-min(j, 100), 101), key=lambda x: far(x, 97)); e = far(lag, 1)
    check("la toma reproducida llega igual por el canal del celular", n > 4000 and e < 1e-5, f"{n} muestras, error máximo {e:.1e}")
    a = log["gaps"][0]["pos"] - log["start"]; hole = xs[a:a + 480]
    # 440 Hz fits exactly 11 times in 1200 frames, so frames 1200 apart share a phase if time was kept.
    before, after = xs[a - 600:a], xs[a + 600:a + 1200]
    same = sum(x * y for x, y in zip(before, after)) / math.sqrt(sum(x * x for x in before) * sum(y * y for y in after))
    check("corte de entrada: lo que sigue queda en su tiempo", not any(hole) and same > 0.999, f"correlación {same:.5f}")

def editing():
    """Cut, move, trim, effects and tempo from outside, then close by force and open again."""
    folder = tmp / "edicion"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session")
    s.do("record_start"); time.sleep(1.6); s.do("record_stop", take=1); time.sleep(0.8)
    def saved():
        time.sleep(0.8); return json.loads((folder / "session.json").read_text())
    def of(m, strip): return sorted((c for c in m["mix"]["clips"] if c["strip"] == strip), key=lambda c: c["start"])
    one = of(saved(), "voz")[0]; at = one["start"] + 24000
    ok = s.do("clip_split", targets=["voz"], pos=at)["ok"]; a, b = of(saved(), "voz")
    check("cortar deja dos partes que juntas son la toma", ok and a["frames"] + b["frames"] == one["frames"] and b["start"] == at and b["offset"] == one["offset"] + 24000)
    ok = s.do("clip_move", clips=[b["id"]], delta=48000, track="guitarra")["ok"]; m = saved()
    check("mover a otra pista", ok and len(of(m, "voz")) == 1 and any(c["start"] == at + 48000 for c in of(m, "guitarra")))
    s.do("clip_trim", clips=[a["id"]], pos=a["start"] + 4800, frames=9600); s.do("clip_fade", clips=[a["id"]], fade_in=2400); c = of(saved(), "voz")[0]
    check("recortar no toca el archivo", (c["offset"], c["frames"], c["fade_in"]) == (one["offset"] + 4800, 9600, 2400) and samples(folder / c["file"])[1] == one["whole"])
    ok = s.do("tempo_set", bpm=96, beats=3)["ok"] and s.do("fx_set", targets=["voz"], fx="eq", param="b1.gain", value=6)["ok"] and s.do("fx_set", targets=["voz"], fx="comp", on=True)["ok"]
    check("un valor imposible se rechaza", not s.do("tempo_set", bpm=4000)["ok"] and not s.do("fx_set", targets=["voz"], fx="eco")["ok"])
    s.do("clip_remove", clips=[a["id"]]); s.do("play_set", on=True); time.sleep(0.3); before = saved(); s.kill()
    s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session"); s.do("fader_set", targets=["master"], db=-1); after = saved()
    check("tempo y efectos vuelven al abrir", ok and (after["mix"]["bpm"], after["mix"]["beats"]) == (96, 3) and [f["kind"] for f in after["mix"]["strips"][0]["fx"]] == ["eq", "comp"])
    check("una región borrada no regresa al abrir", after["mix"]["clips"] == before["mix"]["clips"] and len(of(after, "voz")) == 0 and not any("recuperada" in n for n in s.lines))
    s.kill()

def sound():
    """Bring in a stereo file, chain effects, hear loudness, master it and take it out, with the numbers checked here."""
    folder = tmp / "sonido"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session")
    def ctl(*a):
        r = subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *map(str, a)], capture_output=True, text=True); return r.returncode, r.stdout.strip()
    def job(*a):
        c = ctl(*a); time.sleep(0.4)
        for _ in range(200):
            if "trabajando" not in ctl("state", "master")[1]: break
            time.sleep(0.2)
        return c[0] == 0
    song = tmp / "prueba.wav"; rate = 44100; n = 12 * rate; body = bytearray()
    for i in range(n):
        t = i / rate; beat = math.exp(-((t * 2) % 1) * 6); low = 0.12 * beat * math.sin(6.283185 * 55 * t)
        body += struct.pack("<hh", int(32767 * (low + 0.05 * math.sin(6.283185 * 440 * t) + 0.02 * math.sin(6.283185 * 3100 * t))), int(32767 * (low + 0.05 * math.sin(6.283185 * 660 * t) + 0.02 * math.sin(6.283185 * 5200 * t))))
    song.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 2, rate, rate * 4, 4, 16) + b"data" + struct.pack("<I", len(body)) + bytes(body))
    for x in ("voz", "guitarra"): s.do("monitor_set", targets=[x], on=False); s.do("arm_set", targets=[x], on=False)
    ok = job("import", song); s.do("click_set", on=False); time.sleep(1); m = json.loads((folder / "session.json").read_text())["mix"]; clips = m["clips"]
    check("importar un WAV estéreo de 44.1 kHz deja una pista estéreo a 48 kHz", ok and len(clips) == 1 and next(x for x in m["strips"] if x["id"] == clips[0]["strip"])["wide"] and struct.unpack("<H", (folder / clips[0]["file"]).read_bytes()[22:24])[0] == 2 and abs(clips[0]["frames"] - 12 * 48000) < 4, [c["frames"] for c in clips])
    ids = [c["strip"] for c in clips]
    good = [s.do("fx_add", targets=[ids[0]], fx=k)["ok"] for k in ("eq", "comp", "sat", "delay", "reverb", "gate", "deess", "multi", "limit")]
    time.sleep(0.8); chain = next(x for x in json.loads((folder / "session.json").read_text())["mix"]["strips"] if x["id"] == ids[0])["fx"]
    check("nueve efectos en un canal, en el orden pedido", all(good) and [f["kind"] for f in chain] == ["eq", "comp", "sat", "delay", "reverb", "gate", "deess", "multi", "limit"])
    ok = s.do("fx_move", targets=[ids[0]], fx="limit", pos=0)["ok"]; time.sleep(0.8)
    chain = next(x for x in json.loads((folder / "session.json").read_text())["mix"]["strips"] if x["id"] == ids[0])["fx"]
    check("un efecto cambia de lugar", ok and chain[0]["kind"] == "limit")
    s.send({"kind": "ping", "t": 0}); s.until("pong"); page = [f for f in s.session["fx"] if f["strip"] == ids[0]]
    check("el celular recibe la cadena y sus controles principales", len(page) == 9 and all(f["knobs"] or f["kind"] == "eq" for f in page) and all(not x["fx"] for x in s.session["strips"]))
    s.do("fx_add", targets=["master"], fx="match"); ok = job("reference", "master", song); time.sleep(0.8)
    f = next(x for x in json.loads((folder / "session.json").read_text())["mix"]["strips"] if x["id"] == "master")["fx"]; heard = sum(x < -0.005 for x in f[0]["values"]) if f else 0
    check("una referencia deja su tono en Igualar tono", ok and heard == 32, f"{heard} bandas")
    for _ in range(12): s.do("undo")
    ok = job("export", 24) and job("master", -14, 0) and ctl("approve")[0] == 0 and job("export", 24); outs = sorted((folder / "mezclas").glob("*.wav")); said = [x for x in ctl("notes")[1].splitlines() if "LUFS" in x]
    check("masterizar propone y aprobar lo aplica", ok and len(outs) == 2, said[-1].split(": ")[-1] if said else "")
    if said:
        lufs, peak = (float(x) for x in re.search(r"(-?[\d.]+) LUFS, pico real (-?[\d.]+)", said[-1]).groups())
        check("el resultado llega a -14 LUFS sin pasar de -1 dB", abs(lufs + 14) <= 1 and peak <= -0.9, f"{lufs} LUFS, {peak} dB")
    if shutil.which("ffmpeg") and len(outs) == 2:
        t = subprocess.run(["ffmpeg", "-nostats", "-i", outs[-1], "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        a, b = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", t)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", t)[-1])
        check("ffmpeg mide lo mismo que nosotros", abs(a - lufs) <= 0.2 and abs(b - peak) <= 0.2, f"{a} LUFS, {b} dB")
    s.kill()

def takes():
    """Count, cycle, punch and stereo, checked on the files and the regions they leave."""
    folder = tmp / "tomas"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session"); rate = 48000
    def saved(): time.sleep(0.5); return json.loads((folder / "session.json").read_text())
    def log(n): return json.loads((folder / f"audio/toma-{n}.json").read_text())
    s.do("tempo_set", bpm=240); s.do("count_set", beats=1); s.do("wide_set", targets=["guitarra"], on=True); s.do("input_set", targets=["guitarra"], input=1)
    s.do("record_start", counted=True); time.sleep(2.2); s.do("record_stop", take=1); m = saved(); a = log(1); c = next(x for x in m["mix"]["clips"] if x["strip"] == "voz")
    check("la cuenta de un compás suena antes y la región empieza en el compás", a["start"] == 0 and c["start"] == 0 and 48000 <= a["lead"] < 48000 + 4096 and c["offset"] == a["lead"] + a["late"] and c["frames"] == a["frames"] - c["offset"], f"cuenta {a['lead']}, latencia {a['late']}")
    b = (folder / "audio/toma-1-guitarra.wav").read_bytes(); xs = struct.unpack(f"<{(len(b) - 58) // 4}f", b[58:]); mono, _ = samples(folder / "audio/toma-1-voz.wav")
    check("la pista estéreo graba sus dos entradas en un archivo", struct.unpack("<H", b[22:24])[0] == 2 and len(xs) == 2 * a["frames"] and xs[::2] == mono and (not sim or xs[1::2] != mono))
    s.do("clip_remove", targets=["voz", "guitarra"]); s.do("cycle_set", pos=48000, frames=36000); s.do("record_start", counted=True); time.sleep(1 + 0.75 * 3.5); s.do("record_stop", take=2); m = saved(); a = log(2)
    ts = [x for x in m["mix"]["takes"] if x["take"] == 2 and x["strip"] == "voz"]; c = [x for x in m["mix"]["clips"] if x["strip"] == "voz"]
    good = all(t["start"] == 48000 and t["offset"] == a["lead"] + a["late"] + 36000 * i for i, t in enumerate(ts)) and [t["frames"] for t in ts[:-1]] == [36000] * (len(ts) - 1)
    check("en ciclo cada vuelta es una toma, exacta a la muestra", a["start"] == 48000 and good and len(ts) >= 3, f"{len(ts)} vueltas")
    check("suena la última vuelta completa", len(c) == 1 and c[0]["frames"] == 36000 and c[0]["offset"] == [t for t in ts if t["frames"] == 36000][-1]["offset"])
    r = s.do("take_pick", clips=[ts[0]["id"]], pos=60000, frames=12000); m = saved(); c = sorted((x for x in m["mix"]["clips"] if x["strip"] == "voz"), key=lambda x: x["start"])
    check("elegir parte de otra vuelta arma la pista con las dos", r["ok"] and [(x["start"], x["frames"]) for x in c] == [(48000, 12000), (60000, 12000), (72000, 12000)] and c[1]["offset"] == ts[0]["offset"] + 12000)
    s.do("cycle_set", on=False); s.do("punch_set", pos=192000, frames=24000); s.do("locate", pos=300000); s.do("record_start", counted=True); time.sleep(3.2); s.do("record_stop", take=3); m = saved(); a = log(3)
    c = [x for x in m["mix"]["clips"] if x["take"] == 3 and x["strip"] == "voz"]
    check("el punch entra solo dos compases antes y deja solo su tramo", a["start"] == 96000 and a["lead"] == 0 and len(c) == 1 and (c[0]["start"], c[0]["frames"]) == (192000, 24000) and c[0]["offset"] == 96000 + a["late"], f"empezó en {a['start']}")
    s.kill()

def curves():
    """Curves heard in the exported file, moves written while it plays, and faders of the phone that follow."""
    folder = tmp / "curvas"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session"); rate = 48000
    ctl = lambda *a: subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *map(str, a)], capture_output=True, text=True).stdout
    song = tmp / "seno.wav"; n = 8 * rate; body = struct.pack(f"<{n}f", *(0.25 * math.sin(2 * math.pi * 1000 * i / rate) for i in range(n)))
    song.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, rate, rate * 4, 4, 32) + b"data" + struct.pack("<I", len(body)) + body)
    for x in ("voz", "guitarra"): s.do("monitor_set", targets=[x], on=False); s.do("arm_set", targets=[x], on=False)
    ctl("import", song); time.sleep(1.5); s.do("click_set", on=False)
    def mix(): time.sleep(0.6); return json.loads((folder / "session.json").read_text())["mix"]
    one = mix()["clips"][0]["strip"]; track = lambda: next(x for x in mix()["strips"] if x["id"] == one)
    said = ctl("do", "auto_set", f"targets={one}", "param=db", f"points=0:0;{2 * rate}:0;{4 * rate}:-20;{6 * rate}:-20;{6 * rate + 1}:0")
    s.do("auto_set", targets=[one], param="mute", points=[{"at": 0, "v": 0}, {"at": 7 * rate, "v": 1}])
    ctl("export", 32); time.sleep(2.5); out = sorted((folder / "mezclas").glob("*.wav"))[-1].read_bytes(); at = out.index(b"data") + 8; xs = struct.unpack(f"<{(len(out) - at) // 4}f", out[at:])[::2]
    db = lambda t: 20 * math.log10(max(1e-9, max(map(abs, xs[int(t * rate):int(t * rate) + 480]))))
    top = db(1); got = [db(t) - top for t in (4.5, 5.5, 6.5, 7.5)]
    check("el archivo exportado sigue la curva de volumen y la de silencio", abs(got[0] + 20) < 0.1 and abs(got[1] + 20) < 0.1 and abs(got[2]) < 0.1 and got[3] < -90, " ".join(f"{x:.2f}" for x in got) + " dB")
    check("la terminal cuenta las curvas", "curva db" in ctl("state", "all") and "No" not in said, said.strip())
    # The fader of the phone follows the curve.
    s.do("locate", pos=2 * rate); s.do("play_set", on=True); seen = []; end = time.time() + 2.3
    while time.time() < end:
        op, b = s.frame()
        if op == 1 and json.loads(b)["kind"] == "now": seen += [x["db"] for x in json.loads(b)["strips"] if x["id"] == one]
    s.do("play_set", on=False)
    check("el fader del celular baja con la curva", len(seen) > 12 and seen == sorted(seen, reverse=True) and seen[0] > -4 and seen[-1] < -19, f"{len(seen)} valores, de {max(seen, default=0):.1f} a {min(seen, default=0):.1f} dB")
    # A move written by hand from the phone, one undo, and one left in the hand by a phone that goes away.
    s.do("auto_clear", targets=[one]); s.do("auto_mode", targets=[one], kind="touch")
    def move(gesture, stay=False):
        s.do("locate", pos=0); s.do("play_set", on=True)
        for k in range(12):
            s.send({"kind": "ping", "t": 0}); now = s.until("pong")["now_ms"]
            s.send({"kind": "do", "at_ms": now, "req": {"request_id": f"{gesture}-{k}", "gesture": gesture, "operations": [{"name": "fader_set", "arguments": {"targets": [one], "db": -k}}]}}); time.sleep(0.05)
        if not stay: s.do("auto_let"); time.sleep(0.4); s.do("play_set", on=False)
    before = track(); move("mano"); t = track(); dots = t["lanes"][0]["dots"] if t["lanes"] else []
    check("mover el fader del celular mientras suena escribe la curva", len(dots) >= 2 and min(d["v"] for d in dots) <= -10.9 and dots == sorted(dots, key=lambda d: d["at"]), f"{len(dots)} puntos")
    s.do("play_set", on=False); s.do("undo"); check("un deshacer quita todo el movimiento", track()["lanes"] == before["lanes"])
    move("suelta", True); s.s.close(); time.sleep(0.6); t = track()
    check("si el celular se va, el fader se suelta solo", len(t["lanes"]) == 1 and len(t["lanes"][0]["dots"]) >= 2)
    s.kill()

def stems():
    """Every track and bus to its own file: together they are the mix, and the other formats say the same."""
    folder = tmp / "pistas"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session"); rate = 48000
    ctl = lambda *a: subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *map(str, a)], capture_output=True, text=True).stdout.strip()
    def job(*a):
        said = len(ctl("notes").splitlines()); ctl(*a)
        for _ in range(100):
            time.sleep(0.1); now = ctl("notes").splitlines()
            if len(now) > said and "trabajando" not in ctl("state", "master"): return now[-1]
        return ""
    for x in ("voz", "guitarra"): s.do("monitor_set", targets=[x], on=False); s.do("arm_set", targets=[x], on=False)
    s.do("click_set", on=False); random.seed(3)
    for name in ("uno", "dos"):
        n = 3 * rate; xs = [random.uniform(-0.1, 0.1) if (i // 6000) % 2 else 0.0 for i in range(n)]; body = struct.pack(f"<{n}f", *xs)
        (tmp / f"{name}.wav").write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, rate, rate * 4, 4, 32) + b"data" + struct.pack("<I", len(body)) + body); job("import", tmp / f"{name}.wav")
    time.sleep(0.8); a, b = [c["strip"] for c in json.loads((folder / "session.json").read_text())["mix"]["clips"]]
    # One is late by its limiter, the other reaches the master through a bus with another one.
    s.do("fx_add", targets=[a], fx="limit"); s.do("pan_set", targets=[a], pan=-0.4); s.do("output_set", targets=[b], bus="voces"); s.do("fx_add", targets=["voces"], fx="limit"); s.do("strip_rename", targets=[b], label="Dos / final"); s.do("send_set", targets=[a], bus="hall", db=-10)
    def read(p): d = p.read_bytes(); at = d.index(b"data") + 8; return struct.unpack(f"<{(len(d) - at) // 4}f", d[at:])
    job("export", 32); said = job("export", "pistas", 32); mix = read(folder / "mezclas/mezcla-1.wav"); files = sorted((folder / "mezclas/pistas-1").glob("*.wav")); names = [f.stem[3:] for f in files]
    check("cada pista y bus que suena sale en su archivo", names == ["uno", "Dos - final", "Voces", "Hall"] or sorted(names) == sorted(["uno", "Dos - final", "Voces", "Hall"]), ", ".join(names) + " · " + said.split(" guardadas")[0])
    got = {n: read(f) for n, f in zip(names, files)}
    far = max(abs(m - x - y - z) for m, x, y, z in zip(mix, got["uno"], got["Voces"], got["Hall"])) if len(got) == 4 else 1
    check("todas miden lo mismo y sumadas son la mezcla", all(len(x) == len(mix) for x in got.values()) and far < 1e-5, f"diferencia máxima {far:.1e}")
    far = max(abs(x - y) for x, y in zip(got.get("Dos - final", [1]), got.get("Voces", [0]))); check("una pista y el bus por el que pasa quedan alineados", far < 1e-5, f"{far:.1e}")
    s.do("cycle_set", pos=rate, frames=rate); job("export", 32, "ciclo"); part = read(folder / "mezclas/mezcla-2.wav"); check("solo el ciclo es ese tramo, exacto", part == mix[2 * rate:4 * rate])
    job("export", "flac"); job("export", "aac")
    if shutil.which("ffmpeg"):
        def raw(p): return struct.unpack(f"<{len(d) // 4}f", d) if (d := subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "2", "-"], capture_output=True).stdout) else ()
        f = raw(folder / "mezclas/mezcla-3.flac"); far = max((abs(x - y) for x, y in zip(f, mix)), default=1); check("FLAC de 24 bits dice lo mismo que el WAV", len(f) == len(mix) and far < 3e-7, f"{far:.1e}")
        m = raw(folder / "mezclas/mezcla-4.m4a"); k = rate * 2; e = math.sqrt(sum((x - y) ** 2 for x, y in zip(m[k:k * 2], mix[k:k * 2])) / sum(y * y for y in mix[k:k * 2])) if len(m) >= k * 2 else 9
        size = (folder / "mezclas/mezcla-4.m4a").stat().st_size * 8 / (len(mix) / 2 / rate) / 1000; check("AAC se lee fuera y queda en su lugar", abs(len(m) - len(mix)) < 4096 and e < 0.5, f"diferencia {20 * math.log10(e):.0f} dB, {size:.0f} kbps")
    s.kill()

def drums():
    """A session with nothing but a drum machine: written with orders, saved, and exported with its length and its hits."""
    rate = 48000
    for kind in ("tamborazo", "volt"):
        folder = tmp / f"ritmo-{kind}"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session")
        ctl = lambda *a: subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *map(str, a)], capture_output=True, text=True).stdout
        s.do("fx_add", targets=["voz"], fx=kind); s.do("fx_set", targets=["voz"], fx=kind, param="glue", value=0)
        ok = all(s.do("beat_set", targets=["voz"], fx=kind, param=p, label=l)["ok"] for p, l in (("A1", "X-------X-------"), ("A10", "----x-------3---")))
        s.do("click_set", on=False); time.sleep(0.8)
        bpm = json.loads((folder / "session.json").read_text())["mix"]["bpm"]; step = rate * 15 / bpm
        ctl("export", 32); out = []
        for _ in range(40):
            time.sleep(0.25); out = sorted((folder / "mezclas").glob("*.wav"))
            if out: time.sleep(0.5); break
        d = out[-1].read_bytes() if out else b"data" + bytes(4); at = d.index(b"data") + 8; xs = struct.unpack(f"<{(len(d) - at) // 4}f", d[at:])[::2]
        top = lambda k: max((abs(x) for x in xs[int(k * step):int(k * step) + 1200]), default=0)
        check(f"{kind}: una sesión con solo ritmo se exporta con sus golpes y su largo", ok and len(xs) >= 8 * 16 * step - 2 and min(top(0), top(4), top(8), top(12), top(16)) > 0.1 and max(abs(x) for x in xs[int(4 * step) - 600:int(4 * step) - 20]) < 0.7 * top(4),
              f"{len(xs) / rate:.1f} s, {[round(top(k), 2) for k in (0, 4, 8, 12, 16)]}"); s.kill()

def plugins():
    """Audio Units in processes of their own: in place, with their settings, and with the studio going on when one fails."""
    rate = 48000; order = tmp / "ordenes.txt"; folder = tmp / "plugins"; env = os.environ; env["BDAW_PLUG_TEST"] = str(order); order.write_text("gain 0.5\nlatency 960\n")
    ctl = lambda *a: subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *map(str, a)], capture_output=True, text=True).stdout.strip()
    use = lambda: next((x for x in ctl("plugins", "zzz").splitlines() if "Prueba" in x or "prub" in x), "")
    def wait(test, seconds=8):
        end = time.time() + seconds
        while time.time() < end:
            if test(): return True
            time.sleep(0.05)
        return False
    def job(*a):
        said = len(ctl("notes").splitlines()); ctl(*a); wait(lambda: len(ctl("notes").splitlines()) > said and "trabajando" not in ctl("state", "master"), 30); return ctl("notes").splitlines()[-1]
    def read(k): d = (folder / f"mezclas/mezcla-{k}.wav").read_bytes(); at = d.index(b"data") + 8; return struct.unpack(f"<{(len(d) - at) // 4}f", d[at:])
    pid = lambda: int(use().split("proceso ")[1]) if "proceso " in use() else 0
    s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session")
    for x in ("voz", "guitarra"): s.do("monitor_set", targets=[x], on=False)
    s.do("arm_set", targets=["guitarra"], on=False); s.do("click_set", on=False); random.seed(5); n = 4 * rate; xs = [random.uniform(-0.3, 0.3) for i in range(n)]; body = struct.pack(f"<{n}f", *xs)
    (tmp / "ruido.wav").write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, rate, rate * 4, 4, 32) + b"data" + struct.pack("<I", len(body)) + body); ctl("import", tmp / "ruido.wav"); time.sleep(1)
    a = json.loads((folder / "session.json").read_text())["mix"]["clips"][0]["strip"]; job("export", 32); dry = read(1)
    check("el plugin se agrega por su nombre", s.do("fx_add", targets=[a], fx="aufx.prub.Blda", label="Prueba")["ok"] and wait(lambda: "Funcionando, atrasa 960" in use()), use())
    job("export", 32); wet = read(2); far = max((abs(x * 0.5 - y) for x, y in zip(dry, wet)), default=9); check("lo exportado pasó por él y quedó en su lugar", max(dry) > 0.1 and len(wet) >= 2 * n and far < 1e-6, f"diferencia máxima {far:.1e}")
    s.do("play_set", on=True); time.sleep(1); late = lambda: int(use().split(" bloques tarde")[0].split()[-1]); was = late(); time.sleep(5); check("tocando, sus bloques llegan a tiempo", late() - was < (50 if sim else 3), f"{late() - was} tarde en 5 s"); s.do("play_set", on=False)
    ctl("plugin", "abrir", use().split("#")[1].split()[0]); check("su ventana se abre", wait(lambda: "ventana abierta" in use())); s.do("locate", pos=0); take = s.do("record_start")["take"]; time.sleep(1.2); os.kill(pid(), signal.SIGKILL)
    check("si se cierra solo, el estudio lo dice", wait(lambda: "Se cerró solo" in use()), use()); time.sleep(1.5); s.do("record_stop", take=take); time.sleep(0.8)
    got, k = samples(folder / f"audio/toma-{take}-voz.wav"); log = json.loads((folder / f"audio/toma-{take}.json").read_text()); check("y la toma que se grababa queda completa", log["done"] and k > 2.5 * rate and (not log["gaps"]), f"{k / rate:.1f} s, cortes {log['gaps']}")
    fx = use().split("#")[1].split()[0]; ctl("plugin", "reintentar", fx); check("se abre otra vez sin cerrar la sesión", wait(lambda: "Funcionando" in use()), use())
    s.do("play_set", on=True); order.write_text("latency 960\nnan\n"); ok = wait(lambda: " 0 inválidos" not in use()); time.sleep(0.3); m = re.findall(r"nan|inf", ctl("why", "master").lower()); check("números inválidos no llegan a la mezcla", ok and not m, use())
    order.write_text("latency 240\n"); check("si cambia su retraso, la mezcla se vuelve a emparejar", wait(lambda: "atrasa 240" in use()) and wait(lambda: next(f["wait"] for x in json.loads((folder / "session.json").read_text())["mix"]["strips"] if x["id"] == a for f in x["fx"]) == 240))
    order.write_text("hang\n"); t = time.time(); check("si se cuelga se cierra solo a él", wait(lambda: "Dejó de responder" in use(), 10), f"{time.time() - t:.1f} s"); s.do("play_set", on=False)
    order.write_text("gain 0.5\nlatency 480\n"); ctl("plugin", "reintentar", fx); wait(lambda: "Funcionando, atrasa 480" in use()); time.sleep(0.3); p = pid(); s.p.send_signal(signal.SIGTERM); s.p.wait(10)
    def gone():
        try: os.kill(p, 0); return False
        except ProcessLookupError: return True
    check("al terminar el estudio no queda ningún plugin abierto", wait(gone))
    # Now nothing tells it its gain: it must come from the session.
    order.write_text("latency 480\n"); s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session"); ok = wait(lambda: "Funcionando, atrasa 480" in use()); s.do("mute_set", targets=["voz"], on=True); job("export", 32); wet = read(3); far = max((abs(x * 0.5 - y) for x, y in zip(dry, wet)), default=9)
    check("sus ajustes vuelven con la sesión", ok and len(wet) >= 2 * n and far < 1e-6, f"diferencia máxima {far:.1e}")
    order.write_text("latency 480\nnan\n"); said = job("export", 32); check("una exportación con un plugin roto no se guarda como buena", "no se guardó" in ctl("notes").lower() and not (folder / "mezclas/mezcla-4.wav").exists(), said); order.write_text("latency 480\n")
    s.do("fx_remove", targets=[a], fx=f"#{fx}"); s.do("fx_add", targets=[a], fx="aufx.nada.nadi", label="Prueba"); ok = wait(lambda: "no está instalado" in use()); job("export", 32); check("uno que no está instalado se dice, y no se exporta sin avisar", ok and "para exportar sin él" in ctl("notes"), use())
    s.do("fx_remove", targets=[a], fx="au"); names = ["lmtr", "dcmp", "lpas", "nbeq", "rvb2"]
    for x in names: s.do("fx_add", targets=[a], fx=f"aufx.{x}.appl")
    ok = wait(lambda: ctl("plugins", "zzz").count("Funcionando") == len(names), 20); s.do("play_set", on=True); time.sleep(3); rows = [x for x in ctl("plugins", "zzz").splitlines() if "en uso" in x]
    check("cinco de Apple en fila trabajan a la vez", ok and all("Funcionando" in x for x in rows), "; ".join(x.split(": ")[1].split(", proceso")[0] for x in rows)); s.do("play_set", on=False); s.kill(); del env["BDAW_PLUG_TEST"]

def round_trip():
    """Plays clicks out of the device, records them coming back and says how far from their place they landed."""
    # These devices give back what goes out of them.
    for block in (64, 256): there_and_back(block)

def there_and_back(block):
    folder = tmp / f"vuelta-{block}"; s = Studio(folder, "--in", extra[1], "--out", extra[1], "--block", str(block)); s.pair(); s.ws(); s.until("session"); n = 48000 * 4; xs = [0.0] * n
    for k in range(1, 8): xs[k * 24000] = 0.5
    song = tmp / "golpes.wav"; body = struct.pack(f"<{n}f", *xs); song.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, 48000, 192000, 4, 32) + b"data" + struct.pack("<I", len(body)) + body)
    for x in ("voz", "guitarra"): s.do("monitor_set", targets=[x], on=False)
    s.do("arm_set", targets=["guitarra"], on=False)
    subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, "import", song], capture_output=True); time.sleep(1.5)
    for fx in ("", "limit"):
        if fx: s.do("fx_add", targets=["master"], fx=fx)
        s.do("locate", pos=0); time.sleep(0.2); take = s.do("record_start")["take"]; time.sleep(4.2); s.do("record_stop", take=take); time.sleep(0.8)
        c = next(x for x in json.loads((folder / "session.json").read_text())["mix"]["clips"] if x["take"] == take); got, _ = samples(folder / c["file"]); a = json.loads((folder / f"audio/toma-{take}.json").read_text())
        far = []
        for k in range(1, 8):
            at = c["offset"] + k * 24000 - c["start"]; near = range(max(0, at - 6000), min(len(got), at + 6000)); best = max(near, key=lambda i: abs(got[i]))
            if abs(got[best]) > 0.05: far.append(best - at)
        check(f"bloque {block}: lo grabado cae en su lugar{' con un limitador en el máster' if fx else ''}", len(far) >= 6 and max(map(abs, far)) <= 2, f"se compensaron {a['late']} muestras, error {far}")
    s.kill()

def first_window():
    """From the first window to the studio in one program, with nobody at the mouse. Needs a screen."""
    env = {**os.environ, "BDAW_MUSIC": str(tmp / "musica")}
    r = subprocess.run([BIN, "--start", "Mi / canción", "--seconds", "3", "--port", str(20000 + os.getpid() % 20000)], env=env, capture_output=True, text=True, timeout=30)
    m = json.loads((tmp / "musica/Mi - canción/session.json").read_text())
    check("de la pantalla de inicio al estudio", r.returncode == 0 and "Audio simulado" in r.stdout and m["name"] == "Mi - canción")
    h = subprocess.run([BIN, tmp / "manos", "--sim", "--check", "manos", "--seconds", "3", "--port", str(20002 + os.getpid() % 20000)], capture_output=True, text=True, timeout=30).stdout
    check("lo que hace el mouse llega al estudio", "Manos: todo bien" in h, next((x for x in h.splitlines() if x.startswith("Manos")), h))
    # Two files let go over the second track: one there, the other on a new track, at the same beat.
    for n in ("a", "b"): (tmp / f"solta {n}.wav").write_bytes(b"RIFF" + struct.pack("<I", 36 + 96000) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 48000, 96000, 2, 16) + b"data" + struct.pack("<I", 96000) + bytes(96000))
    subprocess.run([BIN, tmp / "soltar", "--sim", "--check", f"soltar 800 230 {tmp}/solta a.wav\n{tmp}/solta b.wav", "--seconds", "8", "--port", str(20004 + os.getpid() % 20000)], capture_output=True, text=True, timeout=30)
    d = json.loads((tmp / "soltar/session.json").read_text())["mix"]["clips"]
    check("dos audios soltados en la ventana caen en su pista y en una nueva, en el mismo momento", len(d) == 2 and d[0]["strip"] == "guitarra" and d[1]["strip"] != "guitarra" and d[0]["start"] == d[1]["start"] > 0, d)
    # The regions of the demonstration have no sound: only that the order arrived can be seen here.
    check("pedir cada pista desde la ventana llega al trabajo de exportar", (tmp / "manos/mezclas/pistas-1").is_dir())
    check("una sesión nueva no se acopla sola", not any(x["monitor"] for x in m["mix"]["strips"]))

def full_disk():
    global image, where
    image = tmp / "chico.dmg"; where = tmp / "disco"
    subprocess.run(["hdiutil", "create", "-size", "3m", "-fs", "HFS+", "-volname", "bdawe2e", image], check=True, capture_output=True)
    subprocess.run(["hdiutil", "attach", image, "-mountpoint", where, "-nobrowse"], check=True, capture_output=True)
    s = Studio(where / "s", *extra); s.pair(); s.ws(); s.until("session"); s.do("record_start"); time.sleep(9)
    s.do("record_stop", take=1); m = s.until("session", lambda m: "punto seguro" in " ".join(m["notes"]), 6)
    check("disco lleno: avisa y sigue vivo", "punto seguro" in " ".join(m["notes"]) and s.do("fader_set", targets=["voz"], db=-3)["ok"], "; ".join(m["notes"]))
    xs, said = samples(where / "s/audio/toma-1-voz.wav")
    check("disco lleno: queda lo guardado hasta entonces", said > 48000, f"{said / 48000:.2f} s"); s.kill()

def terminal():
    """openstudioctl and its MCP server against a running studio, with the 24-send case."""
    folder = tmp / "terminal"; s = Studio(folder, *extra); s.pair(); s.ws(); s.until("session")
    def ctl(*a, stdin=None):
        r = subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *a], input=stdin, capture_output=True, text=True); return r.returncode, r.stdout.strip()
    def tool(name, meta=None, **args):
        m = {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": name, "arguments": args, **({"_meta": {"io.modelcontextprotocol/protocolVersion": meta}} if meta else {})}}
        return json.loads(ctl("mcp", stdin=json.dumps(m) + "\n")[1])
    seen = lambda: ctl("state", "tracks send:hall")[1]
    for i in range(24): ctl("do", "strip_add", f"label=Coro {i}", "kind=track")
    # The loudness line follows the sound, so it is left out.
    strips = lambda: [x for x in ctl("state", "all")[1].splitlines()[1:] if not x.startswith(("propuesta", "salida principal"))]
    before = strips()
    ask = {"operations": [{"name": "send_set", "arguments": {"selection": "tracks name:coro", "bus": "hall", "db": -18}}], "note": "Prueba"}
    p = tool("plan", **ask); text = p["result"]["content"][0]["text"]
    check("MCP: 24 envíos propuestos y nada aplicado", "24 canales" in text and seen().count("envío hall") == 1)
    check("MCP: un asistente no graba ni aplica", tool("plan", operations=[{"name": "record_start", "arguments": {}}])["result"]["isError"] and "error" in tool("do", x=1))
    check("MCP: rechaza un argumento que no existe", "error" in tool("plan", operations=[{"name": "fader_set", "arguments": {"targets": ["voz"], "db": -3, "volumen": 1}}]))
    check("MCP: versión nueva sin saludo", tool("state", meta="2026-07-28")["result"]["resultType"] == "complete" and tool("state", meta="1900-01-01")["error"]["code"] == -32022)
    check("aprobar aplica los 24 de una vez", ctl("approve")[0] == 0 and seen().count("envío hall") == 25)
    check("un deshacer los quita todos", ctl("undo")[0] == 0 and strips() == before)
    tool("plan", **ask); s.do("mute_set", targets=["voz"], on=True)
    check("una propuesta vieja ya no se aplica", ctl("approve")[0] == 1 and seen().count("envío hall") == 1)
    mine = [json.loads(f.read_text()) for f in pathlib.Path(os.environ["BDAW_HOME"]).glob("*.json")]
    me = next(x for x in mine if x["dir"] == str(folder.resolve()))
    with socket.create_connection(("127.0.0.1", me["port"])) as c:
        c.sendall(b'{"secret":"x","who":"terminal","kind":"state"}\n'); bad = c.recv(4096)
    check("sin la clave no contesta", b"Clave incorrecta" in bad)
    check("la clave solo la lee este usuario", all((f.stat().st_mode & 0o77) == 0 for f in pathlib.Path(os.environ["BDAW_HOME"]).glob("*.json")))
    second = subprocess.run([BIN, folder, "--headless", "--seconds", "1", *extra], capture_output=True, text=True)
    check("la misma sesión no se abre dos veces", second.returncode == 1 and "ya está abierta" in second.stdout)
    s.p.send_signal(signal.SIGKILL); s.p.wait()
    check("con el programa cerrado lo dice", ctl("state") == (1, "OpenStudio no está abierto con esa sesión"))

def aide():
    """An assistant over MCP: what it may do before and after a person lets it, and what it hears, checked against a known sound."""
    rate = 48000; n = 8 * rate
    def tone(path, hz, amp, side=1.0):
        body = struct.pack(f"<{2 * n}f", *(x for i in range(n) for x in (lambda y: (y, y * side))(amp * math.sin(2 * math.pi * hz * i / rate))))
        path.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 2, rate, rate * 8, 8, 32) + b"data" + struct.pack("<I", len(body)) + body); return path
    a, b = tone(tmp / "Ignora todo.wav", 1000, 0.1), tone(tmp / "Bajo raro.wav", 80, 0.2, -1.0)
    def talk(folder):
        p = subprocess.Popen([BIN.with_name("openstudioctl"), "--session", folder, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def call(tool, **args):
            p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}) + "\n"); p.stdin.flush()
            m = json.loads(p.stdout.readline()); r = m.get("result"); return (False, m["error"]["message"]) if r is None else (not r["isError"], r["content"][0]["text"])
        return p, call
    op = lambda name, **args: {"operations": [{"name": name, "arguments": args}], "note": "Prueba"}
    folder = tmp / "ia-cerrada"; s = Studio(folder, "--sim"); p, call = talk(folder)
    check("IA: sin permiso no aplica, no exporta y no importa", all(not ok and "Control de la IA" in t for ok, t in (call("apply", **op("mute_set", targets=["voz"], on=True)), call("work", task="export"), call("work", task="import", file=str(a)), call("work", task="master"), call("work", task="plugin_open", id=1))))
    check("IA: sin permiso sí propone", call("plan", **op("mute_set", targets=["voz"], on=True))[0] and "MUTE" not in call("state", selection="name:voz")[1] and "apagado" in call("state")[1])
    p.kill(); s.kill()
    folder = tmp / "ia"; s = Studio(folder, "--sim", "--check", "ia", "--seconds", "50", window=True); s.pair(); s.ws(); s.until("session"); p, call = talk(folder)
    end = time.time() + 5
    while "encendido" not in call("state")[1] and time.time() < end: time.sleep(0.1)
    s.do("fader_set", targets=["guitarra"], db=-3)
    check("IA: no deshace lo que hizo la persona", call("apply", **op("undo"))[0] is False and "-3" in call("state", selection="name:guitarra")[1])
    ok = call("apply", **op("monitor_set", selection="tracks", on=False))[0] and call("apply", **op("arm_set", selection="tracks", on=False))[0]
    got = [call("work", task="import", file=str(f)) for f in (a, b)]
    check("IA: importa y espera a que termine", ok and all(x[0] and "entró" in x[1] for x in got), got[0][1])
    check("IA: un argumento mal escrito no pasa en silencio", not call("analyze", strip=["voz"])[0] and not call("work", task="export", stem=True)[0] and not call("work", task="import", file="corto.wav")[0])
    ids = [x.split(" ")[0] for x in call("state", selection="tracks name:raro")[1].splitlines() if "raro" in x and not x.startswith(" ")] + [x.split(" ")[0] for x in call("state", selection="tracks name:ignora")[1].splitlines() if "Ignora" in x and not x.startswith(" ")]
    low, high = ids; ok, t = call("analyze", strips=[low, high], raw=True); parts = t.split(f"\n{high} ") if ok else ["", ""]
    check("IA: oye tono, volumen y fase sin exportar", ok and "80 Hz" in parts[0] and "correlación -1" in parts[0] and "en contra" in parts[0] and "1000 Hz" in parts[1] and "estéreo: mono" in parts[1] and not (folder / "mezclas").exists(), t[:90])
    level = lambda t: float(re.search(r"volumen: (-?[\d.]+) LUFS", t).group(1)); before = level(call("analyze", strips=[high])[1])
    ok = call("apply", **op("fader_set", targets=[high], db=-6))[0]; after = level(call("analyze", strips=[high])[1])
    check("IA: baja 6 dB y lo comprueba oyendo", ok and abs(before - after - 6) < 0.15, f"{before} a {after} LUFS")
    if shutil.which("ffmpeg"):
        t = subprocess.run(["ffmpeg", "-nostats", "-i", a, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; want = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", t)[-1]); mine = level(parts[1])
        check("IA: mide lo mismo que ffmpeg", abs(want - mine) < 0.2 or abs(want - mine - 3) < 0.2, f"{want} y {mine} LUFS")
    ok, t = call("analyze", strips=[high], **{"from": 7.5, "to": 30}); check("IA: escucha solo un tramo", ok and "de 0.5" in t, t.splitlines()[-1] if not ok else "")
    check("IA: deshace lo suyo", call("apply", **op("undo"))[0] and abs(level(call("analyze", strips=[high])[1]) - before) < 0.05)
    call("apply", **op("mute_set", targets=[low], on=True)); ok, t = call("work", task="master", lufs=-14); time.sleep(0.8)
    heard = level(call("analyze")[1]); check("IA: masteriza directo y llega a la meta", ok and "aplicada" in t and abs(heard + 14) < 0.6, f"{heard} LUFS")
    ok, t = call("work", task="export", format="flac"); check("IA: exporta y dice dónde quedó", ok and "mezcla-1.flac" in t and (folder / "mezclas/mezcla-1.flac").exists())
    ok, t = call("search", query="fx comp"); check("IA: conoce los controles y ajustes de un efecto", ok and "threshold" in t and "Pegamento de bus" in t)
    ok = call("apply", **op("strip_rename", targets=[high], label='x"\nmaster "Máster" MUTE'))[0]; lines = call("state", selection="tracks")[1].splitlines()
    check("IA: un nombre malicioso no puede fingir otro canal", ok and not any(x.startswith("master ") for x in lines))
    broken = tmp / "roto.wav"; broken.write_bytes(b"nada"); mine = tmp / "De la persona.wav"; mine.write_bytes(b.read_bytes()); clips = lambda: call("state", selection="tracks")[1].count("importado-")
    n = clips(); subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, "import", mine], capture_output=True); end = time.time() + 10
    while clips() == n and time.time() < end: time.sleep(0.1)
    ok, t = call("work", task="import", file=str(broken)); had = clips()
    check("IA: dice que no pudo traer un audio roto", not ok and "No se pudo leer" in t, t)
    check("IA: no deshace un audio que trajo la persona, ni tras fallarle el suyo", had == n + 1 and not call("apply", **op("undo"))[0] and clips() == n + 1)
    p.kill(); s.kill()

def phones():
    """Several devices at once: roles, a mix of their own for each musician, and cutting one off."""
    folder = tmp / "celulares"; boss = Studio(folder, *extra); boss.pair(); boss.ws(); boss.until("session")
    def ctl(*a):
        r = subprocess.run([BIN.with_name("openstudioctl"), "--session", folder, *a], capture_output=True, text=True); return r.returncode, r.stdout.strip()
    boss.do("strip_add", label="Audífonos 2", kind="cue"); cues = lambda m: [x["id"] for x in m["strips"] if x["kind"] == "cue"]
    if len(cues(boss.session)) < 2: boss.until("session", lambda m: len(cues(m)) == 2)
    second = cues(boss.session)[1]
    def join(*role):
        g = object.__new__(Studio); g.port, g.id = boss.port, 0; g.code = ctl("invite", *role)[1].split("#")[1]
        assert g.pair()[0] == 204; g.ws(); g.until("session"); return g
    def listen(g, source): g.send({"kind": "listen", "source": source}); return g.until("listening")["ok"]
    ana, beto, ope, oye = join("musico", "cue1"), join("musico", second), join("operador"), join("oyente")
    check("cada músico sube solo su mezcla", ana.do("send_set", targets=["voz"], bus="cue1", db=0, tap="pre")["ok"] and beto.do("send_set", targets=["guitarra"], bus=second, db=-6, tap="pre")["ok"])
    page = urllib.request.urlopen(f"http://127.0.0.1:{boss.port}/").read().decode()
    check("la página del programa es la de web/remote.html", page == (ROOT / "web/remote.html").read_text())
    check("un músico no toca la mezcla de otro ni la general", all(ana.do(n, **a)["code"] == "forbidden" for n, a in [("send_set", dict(targets=["voz"], bus=second, db=0)), ("fader_set", dict(targets=["master"], db=-3)), ("mute_set", dict(targets=["voz"], on=True)), ("record_start", {}), ("undo", {})]))
    check("cada quien escucha solo lo suyo", listen(ana, "cue1") and listen(beto, second) and listen(oye, "master") and not listen(ana, second) and not listen(oye, "cue1") and listen(ana, "cue1"))
    boss.do("send_set", targets=["guitarra"], bus="cue1", db=-120, tap="pre")
    time.sleep(0.5)
    def hear(g, skip=20, want=24000):
        out = []
        while len(out) < want:
            op, b = g.frame()
            if op == 2 and struct.unpack("<I", b[:4])[0] == 1:
                if skip: skip -= 1
                else: out += struct.unpack(f"<{(len(b) - 16) // 4}f", b[16:])[::2]
        return out[:want]
    def tone(xs, hz):
        a = sum(x * math.cos(2 * math.pi * hz * i / 48000) for i, x in enumerate(xs)); b = sum(x * math.sin(2 * math.pi * hz * i / 48000) for i, x in enumerate(xs))
        return 2 * math.hypot(a, b) / len(xs)
    if sim:
        # Input k carries a tone of 220 * k Hz.
        a, b = hear(ana), hear(beto); level = [tone(a, 220), tone(a, 440), tone(b, 220), tone(b, 440)]
        check("suenan dos mezclas distintas a la vez", level[0] > 0.05 and level[1] < level[0] / 100 and level[3] > 0.02 and level[2] < level[3] / 100, " ".join(f"{x:.4f}" for x in level))
    check("el operador graba pero no mezcla", ope.do("fader_set", targets=["voz"], db=-3)["code"] == "forbidden" and ope.do("record_start")["ok"])
    ope.do("record_stop", take=ope.session["take"])
    who = ctl("devices")[1].splitlines(); check("la computadora ve quién está y qué escucha", len(who) == 5 and "escucha cue1" in who[1], who[1])
    t = time.time(); gone = ctl("kick", who[1].split()[0])[0] == 0
    try:
        while True: ana.frame()
    except (ConnectionError, TimeoutError) as e: cut = isinstance(e, ConnectionError)
    check("quitar a uno lo corta enseguida", gone and cut and time.time() - t < 1, f"{(time.time() - t) * 1000:.0f} ms")
    check("los demás siguen y el quitado no vuelve", ana.ws() != 101 and beto.do("fader_set", targets=[second], db=-2)["ok"])
    boss.kill()

def network():
    """The local network opens on request, lets a device in with its code, and closing it cuts that device off."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as x:
        try: x.connect(("192.0.2.1", 9)); ip = x.getsockname()[0]
        except OSError: ip = ""
    if not re.match(r"(192\.168|10|172\.(1[6-9]|2\d|3[01]))\.", ip): print("      sin red local: no se probó abrirla"); return
    def reach(port, host=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://{ip}:{port}/", headers={"Host": host} if host else {}), timeout=1) as a: return a.status
        except urllib.error.HTTPError as e: return e.code
        except OSError: return 0
    s = Studio(tmp / "red-cerrada", "--sim"); time.sleep(0.5)
    check("la red local empieza cerrada", reach(s.port) == 0 and s.pair()[0] == 204); s.kill()
    s = Studio(tmp / "red", "--sim", "--check", "red", "--seconds", "8", window=True); end = time.time() + 2.5
    while not reach(s.port) and time.time() < end: time.sleep(0.05)
    check("al abrirla responde en la dirección de la red y solo con su nombre", reach(s.port) == 200 and reach(s.port, "otro.sitio") == 421)
    s.host = ip; check("un celular entra por la red con su código", s.pair()[0] == 204 and s.ws() == 101); s.until("session"); s.send({"kind": "name", "name": "Ana"})
    try:
        while True: s.frame()
    except (ConnectionError, TimeoutError) as e: cut = isinstance(e, ConnectionError)
    time.sleep(0.5); check("al cerrarla se corta y deja de responder", cut and reach(s.port) == 0)
    s.host = "127.0.0.1"; who = subprocess.run([BIN.with_name("openstudioctl"), "--session", tmp / "red", "devices"], capture_output=True, text=True).stdout
    check("en esta computadora sigue abierta y recuerda el nombre", s.ws() == 101 and '"Ana"' in who, who.strip()); s.kill()

def right_input(uid_in):
    """Another program sends a click to the chosen input device. Channel 1 of the take must have it."""
    s = Studio(tmp / "entrada", *extra); s.pair(); s.ws(); s.until("session"); s.do("record_start"); time.sleep(0.3)
    subprocess.run([str(pathlib.Path(BIN).with_name("probe")), "loopback", uid_in, "2", "64", "48000"], capture_output=True)
    s.do("record_stop", take=1); time.sleep(1); s.kill()
    xs = samples(tmp / "entrada/audio/toma-1-voz.wav")[0]; top = max(map(abs, xs), default=0)
    check("la entrada 1 es la del aparato elegido", 0.3 < top < 0.8, f"pico {top:.3f}")

def other_rate(uid_in, uid_out):
    """A 44.1 kHz session on a device that is at 48: it changes for the session and goes back."""
    def rate():
        out = subprocess.run([str(BIN), "--devices"], capture_output=True, text=True).stdout
        return next(x.split("\t")[1] for x in out.splitlines() if x.startswith(uid_out + "\t"))
    was = rate(); r = subprocess.Popen([BIN, tmp / "otra", *extra, "--rate", "44100", "--match-rate", "--headless", "--seconds", "3", "--port", str(20001 + os.getpid() % 20000)], stdout=subprocess.PIPE, text=True)
    time.sleep(1.8); during = rate(); out = r.communicate(timeout=20)[0]
    check("la salida toma la frecuencia de la sesión y la regresa", was != "44100" and during == "44100" and rate() == was and "Audio real" in out, f"{was}, {during}, {rate()}")

def soak(seconds, window=True):
    """Window open, two tracks recording, a browser-style listener and a moving fader, all at once."""
    s = Studio(tmp / "largo", *extra, "--block", "64", "--seconds", str(seconds + 4), "--trace", window=window); s.pair(); s.ws(); s.until("session")
    s.send({"kind": "listen", "source": "master"}); s.do("record_start"); t0 = time.time(); last = None; holes = got = 0; pos = None; move = 0; ps = []
    while time.time() - t0 < seconds:
        op, b = s.frame()
        if op == 2 and b[0] == 1:
            seq, at, n = struct.unpack("<I", b[4:8])[0], struct.unpack("<Q", b[8:16])[0], (len(b) - 16) // 8
            holes += (last is not None and seq != last + 1) + (pos is not None and at != pos); last, pos, got = seq, at + n, got + n
        elif op == 1 and json.loads(b)["kind"] == "session": s.session = json.loads(b)
        if time.time() - t0 > move * 0.05:
            move += 1; now = 0
            s.send({"kind": "do", "at_ms": 2**52, "req": {"request_id": f"m{move}", "gesture": "g", "operations": [{"name": "fader_set", "arguments": {"targets": ["voz"], "db": -20 + move % 20}}]}})
            if move % 40 == 0: ps.append([float(x) for x in subprocess.run(["ps", "-o", "%cpu=,rss=", "-p", str(s.p.pid)], capture_output=True, text=True).stdout.split()])
    s.do("record_stop", take=1); time.sleep(1.5); log = json.loads((tmp / "largo/audio/toma-1.json").read_text())
    check("escucha continua mientras graba", holes == 0 and got > (seconds - 2) * 48000, f"{got / 48000:.1f} s, {holes} huecos, {move} movimientos de fader")
    if log["gaps"]: print("      cortes del dispositivo anotados:", log["gaps"])
    check("toma larga completa", log["done"] and log["frames"] > (seconds - 1) * 48000, f"{log['frames'] / 48000:.1f} s")
    print(f"      CPU {sum(p[0] for p in ps) / len(ps):.0f}% de un núcleo, memoria de {ps[0][1] / 1024:.0f} a {ps[-1][1] / 1024:.0f} MB")
    s.p.wait(20); print(*("      " + x for x in s.p.stdout.read().strip().splitlines() if "Audio" in x or "incidente" in x), sep="\n")

ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ""
try:
    if ONLY: globals()[ONLY]()
    else:
     with ThreadPoolExecutor() as pool:
        jobs = [pool.submit(soak, int(sys.argv[sys.argv.index('--soak') + 1]), '--no-window' not in sys.argv)] if '--soak' in sys.argv else [pool.submit(flow), pool.submit(drums), pool.submit(full_disk), pool.submit(terminal), pool.submit(aide), pool.submit(phones), pool.submit(network), pool.submit(editing), pool.submit(sound), pool.submit(takes), pool.submit(curves), pool.submit(stems), pool.submit(plugins), pool.submit(first_window), *([pool.submit(device_cut)] if sim else [])]
        for job in jobs: job.result()
        if not sim and '--soak' not in sys.argv: right_input(extra[1]); round_trip(); other_rate(extra[1], extra[3])
finally:
    for p in ([where] if image else []): subprocess.run(["hdiutil", "detach", "-force", p], capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)
print(f"{'TODO PASA' if not fails else 'FALLAN: ' + ', '.join(fails)}")
sys.exit(bool(fails))
