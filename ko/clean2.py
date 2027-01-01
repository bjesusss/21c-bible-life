# 배경음이 있는 곳만 찾아 뺀다. 없는 곳은 원래 소리를 그대로 둔다. 원본은 읽기만 한다.
import subprocess, numpy as np, onnxruntime as ort, soundfile as sf
from clean import SR, N, F, T, CH, TRIM, GEN, stft, istft
class Lec:
    def __init__(self, src, model, threads=0):
        o = ort.SessionOptions(); o.intra_op_num_threads = threads; self.s = ort.InferenceSession(model, o, providers=['CPUExecutionProvider'])
        self.x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, stdout=subprocess.PIPE).stdout, 'f4')
        self.n = -(-len(self.x) // GEN); self.c = {}; self.v = {}
    def sep(self, i):
        a = i * GEN - TRIM; b = a + CH; y = np.zeros(CH, 'f4'); s, e = max(a, 0), min(b, len(self.x)); y[s-a:e-a] = self.x[s:e]
        S = stft(np.stack([y, y]))[:, :F]; I = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[None].astype('f4'); I[:, :, :3] = 0
        R = self.s.run(None, {'input': I})[0][0]; Z = np.zeros((2, N//2+1, T), 'c16'); Z[0, :F] = R[0] + 1j*R[1]; Z[1, :F] = R[2] + 1j*R[3]
        return istft(Z)[:, TRIM:TRIM+GEN].mean(0).astype('f4')
    def hit(self, i):
        """이 조각(5.7초)에 음악이 있는가. 빠진 소리가 말 사이 쉬는 곳에서도 이어지면 음악이다."""
        if i not in self.c:
            v = self.sep(i); o = self.x[i*GEN:(i+1)*GEN]; k = len(o) // 4410 * 4410
            d = 20*np.log10(np.sqrt(((o[:k] - v[:k]).reshape(-1, 4410)**2).mean(1)) + 1e-9) if k else np.array([-99.])
            r = v * 1.021; self.v[i] = r; self.c[i] = float(np.percentile(d, 30)) if k else -99.
        return self.c[i] > -43
    def find(self, every=10, calm=4):
        f = self.x[:len(self.x)//4410*4410].reshape(-1, 4410); f = 20*np.log10(np.sqrt((f**2).mean(1)) + 1e-9)
        low = np.array([np.percentile(f[int(i*GEN/4410):int((i+1)*GEN/4410)+1], 5) if int(i*GEN/4410) < len(f) else -99 for i in range(self.n)]); base = np.percentile(low, 30)
        q = sorted(set(range(0, self.n, every)) | {0, self.n-1} | {i for i in range(self.n) if low[i] > base + 8}); m = set()
        def grow(i, step):
            z = 0
            while 0 <= i < self.n and z < calm: z = 0 if self.hit(i) else z + 1; m.update([i] if not z else []); i += step
        grow(0, 1); grow(self.n - 1, -1)
        for i in q:
            if i not in m and self.hit(i): grow(i, 1); grow(i, -1)
        # 음악이 조각 가운데서 시작하거나 끝나면 그 조각은 놓치기 쉽다. 앞뒤로 한 조각씩 넓히고, 음악 사이의 짧은 틈(3조각까지)도 함께 뺀다
        m = {j for i in m for j in (i-1, i, i+1) if 0 <= j < self.n}; o = sorted(m)
        for a, b in zip(o, o[1:]):
            if b - a <= 4: m.update(range(a, b))
        return sorted(m)
    def run(self, dst, full=False):   # full: 작은 음악이 처음부터 끝까지 깔린 편은 모두 뺀다
        m = set(range(self.n)) if full else set(self.find()); y = self.x.copy(); fade = SR // 4
        g = np.zeros(self.n * GEN, 'f4')
        for i in m: g[i*GEN:(i+1)*GEN] = 1
        for i in range(1, self.n):          # 경계는 음악이 없는 쪽에서 0.25초 동안 부드럽게 잇는다
            if (i in m) and (i-1 not in m): g[i*GEN-fade:i*GEN] = np.linspace(0, 1, fade)
            if (i-1 in m) and (i not in m): g[i*GEN:i*GEN+fade] = np.linspace(1, 0, fade)
        for i in {j for k in m for j in (k-1, k, k+1) if 0 <= j < self.n}:
            if i not in self.v: self.hit(i)
            a = i*GEN; k = min(GEN, len(y) - a); w = g[a:a+k]; y[a:a+k] = y[a:a+k] * (1-w) + self.v[i][:k] * w
        sf.write(dst, np.clip(y, -1, 1), SR, subtype='PCM_16'); r = []
        for i in sorted(m):
            s, e = round(i*GEN/SR, 1), round(min((i+1)*GEN, len(y))/SR, 1)
            if r and r[-1][1] == s: r[-1][1] = e
            else: r.append([s, e])
        return r, len(y)/SR, len(self.c), self.n
