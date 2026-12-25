"""배포 묶음: work/party_title/out(build_equip.py --iso 결과) 트랙 1 ↔ 원본 → dist/GrandiaDigitalMuseum_KR_<버전>/ + dist/gdm_KR_<버전>.zip (적용 되풀이 검사까지). python tools/make_dist.py v0.91"""
import sys, os, re, subprocess, hashlib, zipfile
V = sys.argv[1]; N = 'Grandia - Digital Museum (Japan) (Rev A) (10M)'; X = 'C:/claude/utils/xdelta.exe'; P = 'dist/GrandiaDigitalMuseum_KR_' + V
o = 'work/party_title/out/%s (Track 1).bin' % N; s = 'D:/hospi/My Documents/한글패치/SS/ss/%s/%s (Track 1).bin' % (N, N); x = P + '/GrandiaDigitalMuseum_KR_%s.xdelta' % V; c = 'work/out/chk.bin'
h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest().upper()
assert h(s) == '59B19105615CA37886E1E0542FF2967E'
subprocess.run([X, '-e', '-9', '-S', 'djw', '-f', '-s', s, o, x], check=True); subprocess.run([X, '-d', '-f', '-s', s, x, c], check=True)
a = h(o); assert a == h(c); os.remove(c)
r = P + '/readme.txt'; t, n = re.subn('패치md5 : [0-9A-F]{32}', '패치md5 : ' + a, open(r, encoding='utf-8-sig').read()); assert n == 1; open(r, 'w', encoding='utf-8-sig', newline='\r\n').write(t)
z = 'dist/gdm_KR_%s.zip' % V
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f: [f.write(P + '/' + i, i) for i in sorted(os.listdir(P))]
print('패치md5', a, 'zip', h(z))
