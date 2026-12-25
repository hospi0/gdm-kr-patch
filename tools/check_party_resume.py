"""크래시 스테이트 램에서: 새 SVLD 첫 함수(신호 1) → 01FF 채움 → 0x06040228 호출부부터 0x0604022C 까지 진짜 함수로"""
import sys,struct; sys.path[:0]=['tools']; sys.stdout.reconfigure(encoding='utf-8')
import build_party_title as P, sh2sim as S
t,s,*_=P.build(); m=S.Mem(); h=m.add(0x6000000,0x100000,open('work/mem/crash1/WorkRAMH.bin','rb').read()); l=m.add(0x200000,0x100000,open('work/mem/crash1/WorkRAML.bin','rb').read())
ST=0xEDD0; g=lambda o,n=2: bytes(h[ST+o:ST+o+n]).hex()
print('멈춤 때 +8',g(8),'+5B2',g(0x5b2),'+5B4',g(0x5b4),'+5B7',g(0x5b7,1),'+57',g(0x57,1),'7ff02',h[0x7ff02])
h[0x40318:0x4031c]=bytes.fromhex('06057f9c'); h[0xb2000:0xb2000+len(s)]=s
S.run(m,m.r32(0x60b2000),[0]*15+[0x6001F00],stop=0x6001000); h[0xb0000:0xd0000]=b'\x01\xff'*0x10000
R=[0xf0,0x6071eb0,0x6072e60,0x602be00,0,0xfff0,0xffbf,0xffdf,0x6072638,0x6072630,0x607263c,0,0x6072640,0x6072648,0x6071eb8,0x6002124]
b=bytes(h); log=[]
import collections
hook=lambda n:(lambda r,mm: log.append((n,[hex(x) for x in r[4:8]])))
try:
    r,n=S.run(m,0x6040226,R,stop=0x604022c,calls={0x6053074:hook('소리 06053074'),m.r32(0x601c038):hook('소리 [0601C038]'),0x603dca6:hook('장면 바꾸기 0603DCA6')})
    print('돌아옴, 명령',n,'r8~r15 보존',r[8:]==R[8:])
except Exception as e: print('흉내 멈춤',type(e).__name__,e)
print(log); print('지도 다음 번호 0607E03E',bytes(h[0x7e03e:0x7e040]).hex(),'7ff00',bytes(h[0x7ff00:0x7ff04]).hex())
for c in range(8): print(c+1,'레벨',h[ST+0x10c+128*c+3],'HP',struct.unpack_from('>2H',h,ST+0x10c+128*c+10))
ch=[i for i in range(len(b)) if b[i]!=h[i]]; out=[]
for i in ch:
    if out and i-out[-1][1]<=8: out[-1][1]=i
    else: out.append([i,i])
print('바뀐 구역',[(hex(0x6000000+a),hex(0x6000000+z)) for a,z in out])
