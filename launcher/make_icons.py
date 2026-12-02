from PIL import Image, ImageDraw
import math
def icon(size, pad=0.0, full=True):
    S=size*4; im=Image.new('RGB',(S,S),(0,0,0)); d=ImageDraw.Draw(im)
    cx=cy=S/2; R=S*(0.5-0.17-pad); cyan=(0,229,255); dim=(0,110,125)
    # wireframe grid floor hint
    for i in range(1,8):
        y=S*0.62+ (S*0.38)*(i/8)**1.6
        d.line([(S*0.08,y),(S*0.92,y)],fill=(0,45,52),width=max(1,S//300))
    for k in range(-6,7):
        d.line([(cx+k*S*0.012,S*0.62),(cx+k*S*0.09,S)],fill=(0,45,52),width=max(1,S//300))
    # ouroboros: ring with gap, arrow head eating tail; hexagon inside
    w=int(S*0.045)
    d.arc([cx-R,cy-R,cx+R,cy+R],start=-60,end=250,fill=cyan,width=w)
    d.arc([cx-R*0.80,cy-R*0.80,cx+R*0.80,cy+R*0.80],start=-40,end=230,fill=dim,width=max(2,w//3))
    a=math.radians(250); hx,hy=cx+R*math.cos(a),cy+R*math.sin(a)
    tx,ty=-math.sin(a),math.cos(a); nx,ny=math.cos(a),math.sin(a)
    L=S*0.11; Wd=S*0.065
    d.polygon([(hx+tx*L,hy+ty*L),(hx-nx*Wd-tx*L*0.1,hy-ny*Wd-ty*L*0.1),(hx+nx*Wd-tx*L*0.1,hy+ny*Wd-ty*L*0.1)],fill=cyan)
    # hexagon wireframe
    r=R*0.52; pts=[(cx+r*math.cos(math.radians(60*i+30)),cy+r*math.sin(math.radians(60*i+30))) for i in range(6)]
    d.line(pts+[pts[0]],fill=cyan,width=max(2,w//2))
    for p in pts: d.line([(cx,cy),p],fill=dim,width=max(1,w//5))
    d.ellipse([cx-S*0.02,cy-S*0.02,cx+S*0.02,cy+S*0.02],fill=cyan)
    return im.resize((size,size),Image.LANCZOS)
icon(180,0.0).save('apple-touch-icon.png')
icon(192).save('icon-192.png'); icon(512).save('icon-512.png'); icon(512,0.06).save('icon-maskable-512.png')
