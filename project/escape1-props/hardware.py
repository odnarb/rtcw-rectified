"""Original desk and electrical equipment for Escape."""
from mesh import (Mesh, X,Y,Z, BLACK,BLUE,BRASS,NICKEL,BONE,RED,IRON,RUBBER,
                  OAK,WALNUT,OLIVE,PAPER,LETTER,LINEN,pi,tau,sin,cos,np)


# Thin enamel strokes stamped on the caps. Index a 3 by 5 grid from the
# upper left, row by row, using 0..9 and a..e for the last five points.
STROKES = {
    'A':'c1e 68', 'B':'c015769de87', 'C':'2139de', 'D':'c015bdc',
    'E':'20ce 67', 'F':'c02 67', 'G':'219deb7', 'H':'0c 68 2e',
    'I':'02 1d ce', 'J':'2bd9', 'K':'0c 26e', 'L':'0ce', 'M':'c072e',
    'N':'c0e2', 'O':'315bd93', 'P':'c01576', 'Q':'315bd93 7e',
    'R':'c01576 7e', 'S':'2137bdc', 'T':'02 1d', 'U':'09db2', 'V':'0d2',
    'W':'0c7e2', 'X':'0e 2c', 'Y':'072 7d', 'Z':'02ce',
    '1':'31d ce', '2':'315ce', '3':'0157bdc', '4':'268 2e',
    '5':'2067bdc', '6':'1369db76', '7':'02c', '8':'31579db73',
    '9':'db51378', '0':'315bd93 c2', ',':'ac', '.':'ad', '-':'68',
    '+':'68 4a', '?':'3157  ad', '/':'c2', '*':'68 1d 3b 59'
}


def legend(m, center, char):
    def point(c):
        j=int(c,16)
        return center+(j%3-1)*.158*X+(2-j//3)*.113*Y
    for path in STROKES[char].split():
        for i in range(len(path)-1):
            p,q=map(point,path[i:i+2])
            t=(q-p)*(.038/np.linalg.norm(q-p))
            u=np.cross(Z,t)
            m.face(LINEN,[p-t-u,q+t-u,q+t+u,p-t+u],Z)


def typewriter():
    m = Mesh()
    # The retail origin is slightly to the left of the carriage center.
    m.origin = np.array([1.18, 0, 0])
    for s in (-1,1):
        for t in (-1,1):
            m.rod(RUBBER,(s*6.78, .6+t*6,.08),(s*6.78,.6+t*6,.64),.61)
    m.case(BLACK,(0,.45,1.04),(15.6,15.55,1.2),.62,BLUE)
    m.case(BLUE,(0,.5,.66),(15.73,15.6,.2),.39)
    # Keyboard bed with stair-stepped key levers, individually rimmed caps
    # and a full-width space bar on its own pivots.
    for row,keys in enumerate(("YXCVBNM,.-","ASDFGHJKL+*","QWERTZUIOP/","1234567890?")):
        count=len(keys)
        y,z=-4.83+1.34*row,1.8+.54*row
        m.box(BLACK,(0,y,z-.24),(13.3,1.37,.55))
        for i in range(count):
            x=(i-(count-1)*.5)*1.18+.15*(row%2)
            m.rod(BLUE,(x,y,z),(x,y,z+.48),.13,5,False)
            m.rod(NICKEL,(x,y,z+.42),(x,y,z+.62),.50,12)
            m.rod(BLACK,(x,y,z+.62),(x,y,z+.69),.421,12)
            legend(m,np.array([x,y,z+.718]),keys[i])
    for s in (-1,1):
        m.box(BLUE,(s*4,-6.18,1.87),(.32,.28,.83))
        m.case(BLACK,(s*7.02,-3,2.07),(.62,7.2,1.18),.16,BLUE)
    m.case(BLACK,(0,-6.38,2.27),(10.75,.84,.52),.23,NICKEL)
    m.case(BLACK,(0,4.12,3.41),(15.2,8.11,4.2),.58,BLUE)
    m.case(BLUE,(0,4.14,5.53),(15.27,8.14,.3),.48)
    m.box(BRASS,(0,-.035,4.66),(6.2,.134,.9))
    m.box(BLACK,(0,-.119,4.66),(5.98,.08,.67))
    for i in range(-3,4):
        m.box(BRASS,(i*.59,-.174,4.66),(.31,.03,.29 if i else .45))
    # Reel hubs, ribbon, type basket, carriage guides and roller knobs.
    for s in (-1,1):
        x = s*5.05
        m.rod(BLACK,(x,2.39,5.56),(x,2.39,6.16),1.76,24)
        m.rod(BLUE,(x,2.39,6.15),(x,2.39,6.26),1.84,24)
        m.loop(BRASS,(x,2.39,6.25),1.59*X,1.59*Y,.046,22,5)
        for j in range(6):
            t=tau*j/6
            center=np.array([x+1.02*cos(t),2.39+1.02*sin(t),6.26])
            m.rod(BLACK,center,center+Z*.03,.29,8)
        m.rod(NICKEL,(x,2.39,6.24),(x,2.39,6.52),.29,12)
        m.rod(RED,(x,3.55,6.05),(0,4.32,6.7),.105,6)
        m.case(BLUE,(s*6.33,5.85,6.24),(.68,3.76,2.31),.24,NICKEL)
        m.rod(NICKEL,(s*5.78,5.69,7.21),(s*7.85,5.69,7.21),.29,12)
        m.rod(BLACK,(s*7.34,5.69,7.21),(s*8.33,5.69,7.21),.91,20)
        m.rod(BRASS,(s*8.29,5.69,7.21),(s*8.34,5.69,7.21),.44,12)
        m.box(NICKEL,(s*4.45,4.47,7.22),(.17,.24,1.32))
    for i in range(-10,11):
        t=i*.115
        m.rod(NICKEL if i%2==0 else BLUE, (2.99*sin(t),4.32-3.12*cos(t),5.74),
              (.76*sin(t),4.13-.78*cos(t),6.48),.072,5)
    for y,z,r in [(4.46,6.72,.12),(4.72,7.73,.087),(7.28,6.4,.19)]:
        m.rod(NICKEL,(-6.58,y,z),(6.58,y,z),r,10)
    m.rod(RUBBER,(-6.12,5.69,7.21),(6.12,5.69,7.21),1.02,24)
    # Paper wraps around the platen, then curves away. Double sided sheet.
    path = [(5.14,6.32),(4.72,6.77),(4.63,7.26),(4.83,7.88),
            (5.21,8.32),(5.69,8.65),(6.45,9.24),(7.34,10.64)]
    for j,(a,b) in enumerate(zip(path,path[1:])):
        pts=[(-4.85,*a),(4.85,*a),(4.85,*b),(-4.85,*b)]
        v,w=1-j/7,1-(j+1)/7
        uv=[(0,v),(1,v),(1,w),(0,w)]
        m.face(LETTER,pts,uv=uv)
        m.face(PAPER,pts[::-1],uv=uv[::-1])
    m.rod(NICKEL,(-6.4,5.38,7.55),(-7.72,3.12,8.51),.137)
    m.rod(NICKEL,(-7.72,3.12,8.51),(-7.72,.49,8.46),.14)
    m.case(BLACK,(-7.72,.17,8.43),(.49,1.19,.53),.13)
    m.shadow((0,.42,.07),8.30,7.85)
    return m


def handle():
    # Script mover *31 turns about the original lower axle along local Y.
    m=Mesh()
    m.rod(BLUE,(0,-5,0),(0,5,0),.92,16)
    for s in (-1,1):
        m.case(IRON,(0,4.47*s,3.22),(1.44,.98,7.32),.23,NICKEL)
        for z in (0,6.44):
            m.rod(BRASS,(0,4.48*s,z),(0,5.0*s,z),.69,12)
            m.rod(BLACK,(0,4.98*s,z),(0,5.02*s,z),.27,6)
    m.rod(BLUE,(0,-4.55,6.43),(0,4.55,6.43),.55,16)
    m.rod(BRASS,(0,0,6.37),(0,0,7.58),.81,16)
    m.rod(RED,(0,0,7.42),(0,0,10.57),1,18,True,.87)
    m.rod(BRASS,(0,0,10.54),(0,0,10.98),.86,16)
    for j in range(4):
        z=7.85+j*.65
        m.loop(BLACK,(0,0,z),(.99-j*.025)*X,(.99-j*.025)*Y,.051,14,4)
    return m


def dial(m,c,normal,r,angle):
    """Floated bezel, aged dial, individual scale marks and a red needle."""
    normal=np.asarray(normal)
    u,v=np.cross(Z,normal),Z
    m.rod(BLACK,c,c+.47*normal,r,20)
    m.rod(LINEN,c+.47*normal,c+.52*normal,r*.84,20)
    m.loop(BRASS,c+.51*normal,u*r*.91,v*r*.91,r*.085,20,6)
    for a in np.linspace(-2.19,2.19,11):
        w = sin(a)*u+cos(a)*v
        m.rod(BLACK,c+.56*normal+w*.51*r,c+.56*normal+w*.74*r,.036*r,4)
    m.rod(RED,c+.59*normal,c+.59*normal+(sin(angle)*u+cos(angle)*v)*r*.65,.057*r,5)
    m.rod(BLACK,c+.53*normal,c+.69*normal,.123*r,9)


def board():
    m=Mesh()
    # Surround the lever path. Leave its travel and the trigger volume free.
    m.box(IRON,(.10,0,2),(.14,18.84,29.29))
    m.box(BLACK,(.23,0,2.9),(.21,11.63,16.97))
    m.box(BLUE,(.34,0,2.9),(.05,10.74,16.36))
    for y in (-9.47,9.47):
        m.box(BLUE,(.24,y,2),(.62,1.12,30))
        for z in (-11,-3,7,15):
            m.rod(BRASS,(.47,y,z),(.83,y,z),.44,6)
    for z in (-12,16):
        m.box(IRON,(.4,0,z),(.72,18,1.02))
    for y in (-6.55,6.55):
        m.rod(BRASS,(.04,y,-8),(1.06,y,-8),1.28,14)
        m.rod(BLACK,(1.02,y,-8),(2.24,y,-8),1.01,12)
        m.box(NICKEL,(2.29,y,-7.72),(.11,.16,1.04))
    # Adjacent relay cabinet. Original red tag and lower face remain visible.
    m.box(IRON,(2.06,20.62,-10.41),(.1,12.38,17.06))
    for y in (14.45,33.55):
        m.box(IRON,(2.36,y,0),(.65,.77,41.85))
        for z in (-19,-7,6,19):
            m.rod(NICKEL,(2.61,y,z),(2.99,y,z),.38,6)
    for z in (-20.38,20.38):
        m.box(BLUE,(2.32,24,z),(.68,19.5,.92))
    for y in (19.5,28.5):
        for j in range(5):
            z=6+j*2.69
            m.box(BLACK,(2.15,y,z),(.35,6.61,.89))
            m.box(IRON,(2.52,y,z+.52),(.95,6.84,.47))
        dial(m,np.array((2.1,y,.36)),X,3.02,(y-23)*.25)
    for z in (-10,-16):
        for y in (18,23):
            m.rod(BLUE,(2,y,z),(3,y,z),1.68)
            m.rod(BLACK,(3,y,z),(4.41,y,z),1.36)
            m.box(BONE,(4.46,y,z+.42),(.12,.24,1.32))
    return m


def bank():
    m=Mesh()
    for x,z in ((-16,0),(0,16),(16,0)):
        panel(m,x,z)
    return m


def panel(m,x,z):
    m.box(BLACK,(x,.06,z+1.34),(10.13,.18,9.73))
    for dx in (-15.35,15.35):
        m.box(OLIVE,(x+dx,.18,z),(.91,.64,15.68))
    for dz in (-7.46,7.46):
        m.box(OLIVE,(x,.18,z+dz),(30,.64,.94))
    for dx in (-8.7,9.47):
        m.rod(BLACK,(x+dx,0,z-3.36),(x+dx,1.57,z-3.36),1.29,12)
        m.rod(BRASS,(x+dx,1.57,z-3.36),(x+dx,1.78,z-3.36),.71,12)
    dial(m,np.array((x-1,.19,z+1.9)),Y,3.57,.12+x*.012)



def radio():
    m=Mesh()
    panel(m,0,0)
    return m


def small():
    m=Mesh()
    for dx in (-6.3,1.12,9.01):
        dial(m,np.array((dx,.15,3.32)),Y,2.56,-.65+dx*.093)
    return m


def key():
    m=Mesh()
    m.case(BLUE,(0,0,.19),(7.2,11.25,.53),.45,BRASS)
    for s in (-1,1):
        m.rod(BRASS,(2.46*s,3,.37),(2.46*s,3,.97),.51,8)
        m.rod(BRASS,(s,-3.5,.46),(s,-3.5,2.22),.62,8)
    m.rod(NICKEL,(-1,-3.5,2.31),(1,-3.5,2.31),.31)
    m.box(BRASS,(0,-.32,2.21),(1.14,7.04,.4))
    m.rod(BLACK,(0,2.5,2.12),(0,2.5,3.06),1.96,18)
    return m


def desk():
    m=Mesh()
    # Leave room for the switch, microphone and breakable typewriter.
    m.case(WALNUT,(-30,0,.23),(16,19,.44),.24)
    for i in range(3):
        t=.12*(i-1)
        u,v=np.array([cos(t),sin(t),0]),np.array([-sin(t),cos(t),0])
        m.box(PAPER,(-29.8,.03,.49+i*.11),(13.4,17.4,.1),[u,v,Z])
    m.face(LETTER,[(-23,8,.81),(-36.15,6.42,.81),(-34.32,-8.38,.81),(-21.2,-6.8,.81)],Z)
    a,b=np.array([-24,-5,.995]),np.array([-31,2,.995])
    m.rod(WALNUT,a,b,.225,6)
    m.rod(OAK,b,b+(-.65,.65,0),.225,6,True,.044)
    m.rod(BRASS,a,a+(.45,-.45,0),.23,9)
    return m


def mic():
    # The original microphone is a breakable octagonal brush with the head
    # centered one unit behind its front. Wrap it and reuse its collision.
    m=Mesh()
    m.case(BLUE,(0,-1,1.69),(8.1,5.25,.94),.4,BRASS)
    m.case(BLACK,(.5,2.47,1.58),(3.19,1.36,1.12),.18,BRASS)
    m.rod(BRASS,(0,-1,2),(0,-1,2.79),1.98,16)
    m.rod(BLUE,(0,-1,2.73),(0,-1,10.54),1.46,18)
    for z in (3.34,8.91):
        m.rod(NICKEL,(0,-1,z),(0,-1,z+.32),1.53,16)
    m.rod(BLUE,(0,-2.31,13),(0,.29,13),3.31,24)
    for y in (-2.26,.26):
        m.loop(NICKEL,(0,y,13),3.09*X,3.09*Z,.26,24,7)
    m.rod(RUBBER,(0,.28,13),(0,.37,13),2.92,24)
    for j in range(-4,5):
        dz=.59*j
        width=(2.78**2-dz**2)**.5
        m.box(NICKEL,(0,.43,13+dz),(2*width,.19,.23))
    m.box(BRASS,(0,.53,13),(.39,.19,5.66))
    return m
