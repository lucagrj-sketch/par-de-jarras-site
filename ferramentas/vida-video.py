# Junta os quadros da jarra num vídeo leve: fundo da seção (#f4eee5), bordas que somem no fundo.
# Uso: python3 vida-video.py <pasta dos quadros> <saida.mp4> [poster.webp]
import sys, glob, subprocess, os
import numpy as np, cv2
pasta, saida = sys.argv[1], sys.argv[2]; poster = sys.argv[3] if len(sys.argv) > 3 else None
fs = sorted(glob.glob(os.path.join(pasta, 'vida-*.png'))); S = 540
fundo = np.array([0xe5, 0xee, 0xf4], np.float32)   # BGR de #f4eee5
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); cx, cy = S / 2, S * .52
d = np.sqrt(((xx - cx) / (S * .5)) ** 2 + ((yy - cy) / (S * .48)) ** 2)
borda = np.clip((.98 - d) / .2, 0, 1)[..., None]       # 1 no meio, some nas bordas
tmp = '/tmp/vida_comp'; os.makedirs(tmp, exist_ok=True)
for i, f in enumerate(fs):
    im = cv2.imread(f, cv2.IMREAD_UNCHANGED); im = cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
    a = im[..., 3:4] / 255 * borda
    out = im[..., :3] * a + fundo * (1 - a)
    cv2.imwrite(f'{tmp}/{i:04d}.png', out.clip(0, 255).astype(np.uint8))
    if i == 0 and poster: cv2.imwrite(poster, out.clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 85])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '18', '-i', f'{tmp}/%04d.png', '-c:v', 'libx264', '-preset', 'slow', '-crf', '24',
                '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', '-an', saida], check=True)
print(len(fs), 'quadros ->', saida, os.path.getsize(saida) // 1024, 'KB')
