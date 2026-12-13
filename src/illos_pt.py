# Bộ hình riêng cho kênh Phong thuỷ: kem, đỏ đô, vàng kim.
import math
H='<svg viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">'
G="#E8C170"; GL="#F6DFA0"; R="#3A1C63"; R2="#7B2C8F"; CR="#F7EEDB"; INK="#120A22"
import random
def BG(seed=1):
    rnd=random.Random(seed)
    st="".join(f'<circle cx="{rnd.uniform(0,320):.1f}" cy="{rnd.uniform(0,200):.1f}" r="{rnd.choice([.6,.8,1,1.3,1.7]):.1f}" fill="#FFF6DD" opacity="{rnd.uniform(.35,.95):.2f}"/>' for _ in range(46))
    return ('<defs><radialGradient id="pbg" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="#4A2380"/><stop offset=".55" stop-color="#1F0F3D"/><stop offset="1" stop-color="#0B0618"/></radialGradient>'
            '<radialGradient id="pgl" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#F6DFA0" stop-opacity=".55"/><stop offset="1" stop-color="#F6DFA0" stop-opacity="0"/></radialGradient>'
            '<filter id="pglow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            '<rect width="320" height="200" fill="url(#pbg)"/>'+st)
def HALO(cx,cy,r): return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#pgl)"/>'
def T(x,y,s,t,c=INK,w=800,a="middle"): return f'<text x="{x}" y="{y}" text-anchor="{a}" font-family="Montserrat,Arial" font-weight="{w}" font-size="{s}" fill="{c}">{t}</text>'
def pol(cx,cy,r,a): a=math.radians(a-90); return cx+r*math.cos(a), cy+r*math.sin(a)
def octagon(cx,cy,r,rot=22.5): return " ".join("%.1f,%.1f"%pol(cx,cy,r,rot+45*i) for i in range(8))
def cloud(x,y,s=1,c="#B9A6E0",o=.22): return f'<path transform="translate({x} {y}) scale({s})" d="M0 10 q6 -12 16 -4 q6 -10 16 0 q10 -4 10 6 h-42z" fill="{c}" opacity="{o}"/>'
def taiji(cx,cy,r):
    h=r/2
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{INK}"/>'
     f'<path d="M{cx} {cy-r} A{r} {r} 0 0 1 {cx} {cy+r} A{h} {h} 0 0 1 {cx} {cy} A{h} {h} 0 0 0 {cx} {cy-r}Z" fill="{CR}"/>'
     f'<circle cx="{cx}" cy="{cy-h}" r="{r/6:.1f}" fill="{INK}"/><circle cx="{cx}" cy="{cy+h}" r="{r/6:.1f}" fill="{CR}"/>'
     f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{G}" stroke-width="2"/>')
# quẻ: dòng từ trong ra ngoài (1 liền, 0 đứt). Thứ tự Hậu thiên, Nam ở trên, theo chiều kim đồng hồ.
TRI=[("101"),("000"),("110"),("111"),("010"),("001"),("100"),("011")]
def trigram(cx,cy,r,ang,bits,c=GL):
    out=[f'<g transform="translate({cx} {cy}) rotate({ang}) translate(0 {-r})">']
    for j,b in enumerate(bits):
        y=7-j*7
        out.append(f'<rect x="-14" y="{y-2}" width="28" height="4" rx="1" fill="{c}"/>' if b=="1" else f'<rect x="-14" y="{y-2}" width="11" height="4" rx="1" fill="{c}"/><rect x="3" y="{y-2}" width="11" height="4" rx="1" fill="{c}"/>')
    out.append('</g>'); return "".join(out)
def bagua():
    s=[H,BG(3),cloud(18,26,1.1),cloud(252,160,1.2),cloud(262,24,.8,GL,.35),cloud(22,158,.8,GL,.35)]
    s.append(f'<polygon points="{octagon(160,100,92)}" fill="#2A1450" stroke="{G}" stroke-width="2" filter="url(#pglow)"/>')
    s.append(HALO(160,100,70))
    s.append(f'<polygon points="{octagon(160,100,52)}" fill="none" stroke="{G}" stroke-width="1.5" opacity=".7"/>')
    s.append('<g filter="url(#pglow)">'+''.join(trigram(160,100,70,45*i,b) for i,b in enumerate(TRI))+'</g>')
    s.append(taiji(160,100,30)); s.append('</svg>'); return "".join(s)
def luopan():
    s=[H,BG(7),cloud(20,30,1.2,G,.25),cloud(250,150,1.4,G,.25)]
    s.append(HALO(160,100,115)+f'<circle cx="160" cy="100" r="92" fill="{R}" filter="url(#pglow)"/><circle cx="160" cy="100" r="86" fill="none" stroke="{G}" stroke-width="2"/>')
    s.append(f'<circle cx="160" cy="100" r="62" fill="#24103F" stroke="{G}" stroke-width="1.5"/>')
    for i in range(72):
        x1,y1=pol(160,100,86,i*5); x2,y2=pol(160,100,86-(7 if i%9==0 else 4),i*5)
        s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GL}" stroke-width="1"/>')
    for i,lab in enumerate(["B","ĐB","Đ","ĐN","N","TN","T","TB"]):
        x,y=pol(160,100,72,45*i); s.append(T(round(x,1),round(y+5,1),14 if len(lab)==1 else 11,lab,GL))
    s.append(f'<circle cx="160" cy="100" r="40" fill="{CR}" stroke="{G}" stroke-width="2"/>')
    s.append(f'<polygon points="160,64 168,100 160,136 152,100" fill="{INK}"/><polygon points="160,64 168,100 152,100" fill="{R2}"/><circle cx="160" cy="100" r="5" fill="{G}"/>')
    s.append('</svg>'); return "".join(s)
def wheel(cx,cy,r,good,title):
    names=["B","ĐB","Đ","ĐN","N","TN","T","TB"]; s=[]
    for i,n in enumerate(names):
        a0,a1=45*i-22.5,45*i+22.5
        x0,y0=pol(cx,cy,r,a0); x1,y1=pol(cx,cy,r,a1)
        g=n in good
        s.append(f'<path d="M{cx} {cy} L{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}Z" fill="{G if g else "#2C1850"}" stroke="#0B0618" stroke-width="2"/>')
        tx,ty=pol(cx,cy,r*.66,45*i); s.append(T(round(tx,1),round(ty+4.5,1),12 if len(n)==1 else 10,n,INK if g else "#9D8CC4"))
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r*.28:.1f}" fill="{INK}" stroke="{G}" stroke-width="2"/>'); s.append(T(cx,cy+r+18,13,title,G))
    return "".join(s)
def wheels():
    return H+BG(7)+HALO(85,86,80)+HALO(235,86,80)+wheel(85,86,62,{"B","N","Đ","ĐN"},"ĐÔNG TỨ MỆNH")+wheel(235,86,62,{"T","TB","TN","ĐB"},"TÂY TỨ MỆNH")+'</svg>'
def houselight():
    s=[H,BG(7)]
    for i in range(7):
        x,y=pol(62,52,44,100+i*18); s.append(f'<line x1="62" y1="52" x2="{x:.1f}" y2="{y:.1f}" stroke="{GL}" stroke-width="3" stroke-linecap="round"/>')
    s.append(HALO(62,52,48)+f'<circle cx="62" cy="52" r="22" fill="{G}" filter="url(#pglow)"/>')
    s.append(f'<path d="M232 40 q20 -8 34 4 M226 56 q26 -8 44 4 M236 72 q16 -6 28 2" stroke="#B9A27A" stroke-width="3" fill="none" stroke-linecap="round"/>')
    s.append(f'<rect x="112" y="92" width="124" height="88" fill="#E9DEF5" stroke="{INK}" stroke-width="3"/><polygon points="100,96 174,44 248,96" fill="{R2}"/><rect x="100" y="92" width="148" height="8" fill="{G}"/>')
    s.append(f'<circle cx="174" cy="126" r="60" fill="url(#pgl)"/><rect x="128" y="112" width="30" height="28" fill="{GL}" stroke="{INK}" stroke-width="2"/><rect x="190" y="112" width="30" height="28" fill="{GL}" stroke="{INK}" stroke-width="2"/><rect x="160" y="138" width="28" height="42" fill="{R2}"/>')
    s.append(f'<path d="M40 180 h240" stroke="{G}" stroke-width="4"/><path d="M70 180 q8 -26 22 0 M262 180 q8 -22 18 0" fill="#3E6B45"/>')
    s.append('</svg>'); return "".join(s)
def blossom(x,y,r=7,c="#E58FA0"):
    return "".join(f'<circle cx="{x+r*.75*math.cos(math.radians(72*i-90)):.1f}" cy="{y+r*.75*math.sin(math.radians(72*i-90)):.1f}" r="{r*.6:.1f}" fill="{c}"/>' for i in range(5))+f'<circle cx="{x}" cy="{y}" r="{r*.35:.1f}" fill="{G}"/>'
def tet():
    s=[H,BG(7),cloud(230,150,1.3,G,.25)]
    s.append(f'<path d="M0 40 C60 50 90 70 150 64 S240 40 320 30 M90 66 C110 90 120 110 112 130 M210 52 C220 30 240 22 262 18" stroke="#9A7B66" stroke-width="5" fill="none" stroke-linecap="round"/>')
    for x,y,r in [(40,46,8),(72,56,9),(118,68,8),(150,62,10),(186,56,8),(232,44,9),(286,32,8),(104,96,7),(116,124,8),(240,22,7),(262,18,6)]: s.append(blossom(x,y,r))
    s.append(f'<line x1="200" y1="54" x2="200" y2="84" stroke="{INK}" stroke-width="2"/><circle cx="200" cy="114" r="62" fill="url(#pgl)"/><ellipse cx="200" cy="114" rx="30" ry="32" fill="#C0283C" filter="url(#pglow)"/><rect x="186" y="80" width="28" height="7" rx="2" fill="{G}"/><rect x="186" y="141" width="28" height="7" rx="2" fill="{G}"/>')
    s.append(T(200,120,15,"TẾT",GL)+f'<path d="M200 148 v22 M196 170 h8" stroke="{G}" stroke-width="3"/>')
    s.append('</svg>'); return "".join(s)
def door():
    s=[H,BG(7)]
    s.append(f'<rect x="110" y="30" width="100" height="160" fill="{GL}" opacity=".55"/><path d="M110 30 L60 190 L260 190 L210 30Z" fill="{GL}" opacity=".25"/>')
    s.append(f'<rect x="104" y="24" width="112" height="166" fill="none" stroke="{G}" stroke-width="6"/><polygon points="110,30 150,44 150,184 110,190" fill="{R2}"/><circle cx="142" cy="116" r="4" fill="{G}"/>')
    s.append(f'<rect x="232" y="150" width="34" height="30" fill="#C9B79A" stroke="{INK}" stroke-width="2"/><rect x="270" y="160" width="26" height="20" fill="#DCCBAE" stroke="{INK}" stroke-width="2"/><path d="M236 140 l26 0 m-8 -8 l8 8 l-8 8" stroke="{R2}" stroke-width="3" fill="none"/>')
    s.append(f'<path d="M24 190 h272" stroke="{G}" stroke-width="4"/>'+cloud(26,40,1,G,.3)+'</svg>'); return "".join(s)
def altar():
    s=[H,BG(3),cloud(24,30,1.1),cloud(250,36,1)]
    for x in (150,160,170): s.append(f'<line x1="{x}" y1="70" x2="{x}" y2="120" stroke="#E7B07A" stroke-width="3"/><circle cx="{x}" cy="68" r="3" fill="#FF8A3D"/>')
    s.append(f'<path d="M156 60 q-10 -16 4 -28 q12 -10 0 -24 M168 60 q10 -14 -2 -26" stroke="#F3E6CF" stroke-width="2" fill="none" opacity=".6"/>')
    s.append(f'<circle cx="160" cy="110" r="70" fill="url(#pgl)"/><path d="M124 120 h72 l-8 36 h-56z" fill="{G}" filter="url(#pglow)"/><rect x="118" y="114" width="84" height="8" rx="3" fill="{GL}"/>')
    for x in (86,234): s.append(f'<rect x="{x-6}" y="104" width="12" height="52" fill="#F3E6CF"/><path d="M{x} 92 q6 8 0 12 q-6 -4 0 -12" fill="#FF8A3D"/><rect x="{x-12}" y="154" width="24" height="6" fill="{G}"/>')
    s.append(f'<rect x="40" y="160" width="240" height="14" fill="#24103F"/><rect x="40" y="160" width="240" height="3" fill="{G}"/></svg>'); return "".join(s)
def kumquat():
    s=[H,BG(7),cloud(24,30,1.1,G,.3)]
    s.append(f'<path d="M126 150 h68 l-8 40 h-52z" fill="{R2}"/><rect x="120" y="144" width="80" height="10" rx="3" fill="{G}"/><path d="M160 144 v-30" stroke="#5B3A29" stroke-width="6"/>')
    s.append(f'<circle cx="160" cy="84" r="100" fill="url(#pgl)"/><ellipse cx="160" cy="80" rx="74" ry="62" fill="#1F4A3A"/><ellipse cx="140" cy="66" rx="40" ry="30" fill="#2B6150"/>')
    for x,y in [(120,60),(150,44),(186,56),(204,86),(176,98),(136,96),(110,86),(160,72),(196,116),(126,118)]: s.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#F5A53A" filter="url(#pglow)"/><circle cx="{x-2}" cy="{y-2}" r="2" fill="#FFD08A"/>')
    s.append(f'<rect x="222" y="96" width="22" height="34" rx="2" fill="{R2}" transform="rotate(10 233 113)"/><line x1="214" y1="70" x2="228" y2="98" stroke="{G}" stroke-width="1.5"/><circle cx="233" cy="110" r="5" fill="{G}" transform="rotate(10 233 113)"/>')
    s.append('</svg>'); return "".join(s)
ILL_PT={"pt_bagua":bagua(),"pt_luopan":luopan(),"pt_wheels":wheels(),"pt_house":houselight(),"pt_tet":tet(),"pt_door":door(),"pt_altar":altar(),"pt_kumquat":kumquat()}
