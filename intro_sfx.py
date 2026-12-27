# Original sound effects for mojibot_intro.mp4, synthesised and timed to its frames.
# Run: python intro_sfx.py out.wav
import sys, wave
import numpy as np
SR, DUR, FPS = 48000, 6.0, 30
N = int(SR*DUR)
dry, wet = np.zeros((N, 2)), np.zeros((N, 2))
rng = np.random.default_rng(7)
at = lambda f: (f-1)/FPS
tt = lambda d: np.arange(int(SR*d))/SR
midi = lambda m: 440*2**((m-69)/12)

def put(s, f, gain, pan=0.0, rev=.15):
    i = int(at(f)*SR); s = s[:N-i]
    a = (pan+1)*np.pi/4
    st = np.stack([s*np.cos(a), s*np.sin(a)], 1)*gain
    dry[i:i+len(s)] += st; wet[i:i+len(s)] += st*rev
def fade(s, a=.003, r=.01):
    n, m = int(SR*a), int(SR*r); s = s.copy()
    s[:n] *= np.linspace(0, 1, n); s[-m:] *= np.linspace(1, 0, m); return s
def sweep(freq): return 2*np.pi*np.cumsum(freq)/SR
def band(d, centre, q=2.5):
    """noise through a moving band-pass (state variable filter)"""
    n = int(SR*d); x = rng.standard_normal(n); lo = bp = 0.0; out = np.empty(n)
    c = 2*np.sin(np.pi*np.minimum(np.broadcast_to(centre, n), 9000)/SR)
    for i in range(n):
        lo += c[i]*bp; hi = x[i]-lo-bp/q; bp += c[i]*hi; out[i] = bp
    return out/np.abs(out).max()

def fall(d):
    t = tt(d)/d; f = 1250*(420/1250)**t
    return fade(np.sin(sweep(f*(1+.012*np.sin(2*np.pi*11*t*d))))*t**.7, .02, .015)
def thud(d=.35, f0=150, f1=48):
    t = tt(d); s = np.sin(sweep(f1+(f0-f1)*np.exp(-t*28)))*np.exp(-t*13)
    return fade(s + .25*band(d, 900, 1)*np.exp(-t*70), .001)
def boing(d=.55, f=175):
    t = tt(d); fr = f*(1+.9*t/d)*(1+.22*np.exp(-t*5)*np.sin(2*np.pi*13*t))
    p = sweep(fr); return fade((np.sin(p)+.35*np.sin(2*p)+.12*np.sin(3*p))*np.exp(-t*6.5), .004)
def voice(f0, f1, d, v0, v1):
    """tiny robot syllable: buzzy tone through two moving vowel formants"""
    t = tt(d); x = t/d; f = f0+(f1-f0)*x**1.3; p = sweep(f*(1+.02*np.sin(2*np.pi*24*t))); s = 0
    F1, F2 = v0[0]+(v1[0]-v0[0])*x, v0[1]+(v1[1]-v0[1])*x
    for k in range(1, 16):
        h = k*f; a = np.exp(-((h-F1)/260)**2)+.7*np.exp(-((h-F2)/380)**2)+.04
        s = s + a*np.sin(k*p)/k**.35
    return fade(s/np.abs(s).max()*np.minimum(1, x*12)*(1-x**4), .006, .03)
def bell(m, d=1.2, bright=1.0):
    t = tt(d); f = midi(m)
    return fade(sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r, a, k in
                    ((1, 1, 3.2), (2.0, .4*bright, 5), (2.99, .25*bright, 8), (5.4, .12*bright, 14))), .002, .05)
def pluck(m, d=.4):
    t = tt(d); f = midi(m)*(1+.35*np.exp(-t*90))          # pop + marimba
    p = sweep(f); return fade((np.sin(p)+.3*np.sin(4*p)*np.exp(-t*30))*np.exp(-t*11), .001)
def tick(f=1500, d=.09):
    t = tt(d); return fade(np.sin(2*np.pi*f*t)*np.exp(-t*55), .001)
def swish(d, lo, hi):
    x = tt(d)/d; return fade(band(d, lo+(hi-lo)*np.sin(np.pi*x)**1.5, 1.6)*np.sin(np.pi*x)**1.6)

# ---- the cue sheet: sound, frame, volume, pan, reverb -------------------------
put(fall(10/FPS), 2, .16)                                   # drops in
put(thud(), 12, .75); put(boing(), 12.5, .34)               # lands, squashes
put(thud(.2, 120, 60), 24, .28)                             # little bounce settles
for f, g in ((32, .10), (40, .08), (48, .06)): put(swish(.16, 700, 2600), f, g, .35)   # waves
put(voice(330, 400, .17, (420, 1900), (650, 1700)), 33.5, .34, 0, .12)       # "hel-"
put(voice(470, 340, .26, (560, 1000), (400, 800)), 41, .38, 0, .12)          # "-lo!"
put(bell(91, .5, .6), 57, .13, .15, .35); put(tick(2100), 57, .10, .15)      # wink
t = tt(.23); put(fade(np.sin(sweep(240-110*t/.23)*(1+0*t))*(t/.23)*.8), 60, .16)       # crouch
put(swish(.85, 350, 4200), 66, .34, 0, .3)                  # spin
t = tt(.6); x = t/.6; put(fade(np.sin(sweep(260*4**x))*np.sin(np.pi*x)**1.2), 67, .13)
for i, m in enumerate((84, 88, 91, 96, 100, 103)): put(bell(m, .6, .5), 77+i*1.5, .055, (-1)**i*.5, .6)   # becomes the "o"
put(thud(.22, 210, 85), 87, .42); put(pluck(60), 87, .30)   # "o" pops
word = ((90, 67, -.45), (90, 69, .05), (92, 72, .12), (94, 74, .25), (96, 76, .4), (98, 79, .5), (100, 81, .6), (102, 84, .7))
for f, m, p in word: put(pluck(m), f, .30, p, .22)          # m j i n a t o r
put(tick(1700), 103, .13, .05); put(tick(2000), 105, .13, .12)               # dots land
for f, m in ((112, 79), (114, 81), (116, 84)): put(pluck(m, .25), f, .15, -.5, .2)      # t h e
for m, g in ((60, .15), (67, .12), (72, .13), (76, .12)): put(bell(m, 1.8, .4), 125, g, (m-68)*.04, .5)
put(bell(96, 1.6, .7), 126, .15, -.2, .6); put(tick(2600), 126, .10, -.2)    # final wink

# ---- small bright room --------------------------------------------------------
n = int(SR*.9); ir = rng.standard_normal((n, 2))*np.exp(-np.arange(n)/SR*7.5)[:, None]
ir[:int(SR*.012)] = 0; ir /= np.sqrt((ir**2).sum(0))
L = N+n
rev = np.fft.irfft(np.fft.rfft(wet, L, axis=0)*np.fft.rfft(ir, L, axis=0), L, axis=0)[:N]
mix = dry+rev
F = np.fft.rfft(mix, axis=0); fr = np.fft.rfftfreq(N, 1/SR); F *= (fr**4/(fr**4+35**4))[:, None]
mix = np.fft.irfft(F, N, axis=0)
mix[-int(SR*.35):] *= np.linspace(1, 0, int(SR*.35))[:, None]**1.5
mix *= .7/np.abs(mix).max()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR)
    b = np.clip(mix*8388607, -8388608, 8388607).astype("<i4").reshape(-1, 1).view("u1").reshape(-1, 4)[:, :3]
    w.writeframes(b.tobytes())
