import sys, os, wave
import numpy as np

S, OUT = sys.argv[1], sys.argv[2]
SR = 22050

def load(p):
    w = wave.open(p)
    sr, ch = w.getframerate(), w.getnchannels()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        a = a.reshape(-1, 2).mean(axis=1)
    assert sr == SR, (p, sr)
    return a

def save(p, a):
    a = np.clip(a, -1, 1)
    w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((a * 32767).astype(np.int16).tobytes()); w.close()

def place(track, seg, at):
    i = int(round(at * SR))
    if i + len(seg) > len(track):
        track = np.concatenate([track, np.zeros(i + len(seg) - len(track), np.float32)])
    track[i:i + len(seg)] += seg
    return track

def fade(seg, ms=4):
    n = int(SR * ms / 1000)
    seg = seg.copy(); seg[:n] *= np.linspace(0, 1, n); seg[-n:] *= np.linspace(1, 0, n)
    return seg

# Retail sync: the sound starts ~0.14 s after the animation (server event vs predicted anim).
# A retail click at file time t lands on anim time t+0.14 at 14 fps; at 9.2 fps that motion
# happens at (t+0.14)*14/9.2, so the click belongs at that minus 0.14.
LAT, K = 0.14, 14 / 9.2
def target(t):
    return (t + LAT) * K - LAT

retail = load(os.path.join(S, 'wcfg/sound/weapons/mauser/mauser_reload.wav'))
print('retail', len(retail) / SR, 's')

# A: retail split into its three click groups, each moved so its first click hits its new time
groups = [(0.000, 0.300, 0.030), (0.300, 0.850, 0.354), (0.850, len(retail) / SR, 0.938)]
A = np.zeros(1, np.float32)
for s, e, first in groups:
    seg = fade(retail[int(s * SR):int(e * SR)])
    A = place(A, seg, s + (target(first) - first))
    print('A group %.3f-%.3f click %.3f -> %.3f' % (s, e, first, target(first)))

# B: generated one-shots placed at the same moments, levels matched to the retail groups
def peak(x): return float(np.abs(x).max())
gpk = [peak(retail[int(s * SR):int(e * SR)]) for s, e, _ in groups]
def gen(name, onset, at, ref_peak, win=(0.06, 0.25)):
    a = load(os.path.join(S, 'sfx_dl', name + '.wav'))
    seg = fade(a[max(0, int((onset - win[0]) * SR)):int((onset + win[1]) * SR)])
    seg *= ref_peak / (peak(seg) + 1e-9)
    return seg, at - win[0]
B = np.zeros(1, np.float32)
for name, onset, t, ref in [('open_2', 0.185, target(0.030), gpk[0]),
                            ('clip_3', 0.559, target(0.354), gpk[1]),
                            ('close_2', 0.339, target(0.938), gpk[2]),
                            ('close_1', 0.309, target(1.137), gpk[2] * 0.9)]:
    seg, at = gen(name, onset, t, ref)
    B = place(B, seg, at)
    print('B %s at %.3f' % (name, t))

os.makedirs(OUT, exist_ok=True)
save(os.path.join(OUT, 'A_original_retimed.wav'), A)
save(os.path.join(OUT, 'B_elevenlabs_built.wav'), B)
save(os.path.join(OUT, 'original_mauser_reload.wav'), retail)
print('A %.2f s, B %.2f s' % (len(A) / SR, len(B) / SR))
