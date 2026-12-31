# 배경음악 빼기(UVR-MDX-NET-Voc_FT). 원본은 읽기만 한다. 긴 강의도 메모리에 다 올리지 않고 조각으로 처리.
import sys, subprocess, numpy as np, onnxruntime as ort, soundfile as sf
SR, N, HOP, F, T = 44100, 7680, 1024, 3072, 256
CH = HOP * (T - 1); TRIM = N // 2; GEN = CH - 2 * TRIM
WIN = np.hanning(N + 1)[:-1].astype('f4')
def stft(x):
    x = np.pad(x, ((0, 0), (N // 2, N // 2)), mode='reflect')
    fr = np.lib.stride_tricks.sliding_window_view(x, N, axis=1)[:, ::HOP][:, :T] * WIN
    return np.fft.rfft(fr, axis=2).transpose(0, 2, 1)
def istft(S):
    fr = np.fft.irfft(S.transpose(0, 2, 1), n=N, axis=2) * WIN
    out = np.zeros((2, CH + N)); w = np.zeros(CH + N)
    for t in range(T): out[:, t*HOP:t*HOP+N] += fr[:, t]; w[t*HOP:t*HOP+N] += WIN**2
    return (out / np.maximum(w, 1e-8))[:, N//2:N//2+CH]
def run(src, dst, model, limit=None):
    prov = [p for p in ('CUDAExecutionProvider', 'CPUExecutionProvider') if p in ort.get_available_providers()]
    s = ort.InferenceSession(model, providers=prov)
    cmd = ['ffmpeg', '-v', 'error', '-i', src] + (['-t', str(limit)] if limit else []) + ['-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    buf = np.zeros((2, TRIM), 'f4'); total = done = 0; end = False
    with sf.SoundFile(dst, 'w', SR, 2, subtype='PCM_16') as o:
        while not end or done < total:
            while not end and buf.shape[1] < CH:
                b = p.stdout.read(8 * SR * 5)
                if not b: end = True; break
                a = np.frombuffer(b[:len(b)//8*8], 'f4').reshape(-1, 2).T; total += a.shape[1]; buf = np.concatenate([buf, a], 1)
            if done >= total: break
            x = np.pad(buf[:, :CH], ((0, 0), (0, max(0, CH - buf.shape[1]))))
            S = stft(x)[:, :F]; I = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[None].astype('f4'); I[:, :, :3] = 0
            R = s.run(None, {'input': I})[0][0]
            Z = np.zeros((2, N//2+1, T), 'c16'); Z[0, :F] = R[0] + 1j*R[1]; Z[1, :F] = R[2] + 1j*R[3]
            y = istft(Z)[:, TRIM:TRIM+GEN] * 1.021; k = min(GEN, total - done)
            o.write(np.clip(y[:, :k].T, -1, 1)); done += k; buf = buf[:, GEN:]
    if p.wait(): raise SystemExit('ffmpeg 오류: ' + src)
    return total / SR
if __name__ == '__main__': print(run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else None))
