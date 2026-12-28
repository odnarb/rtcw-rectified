"""Original solid geometry for the cell, shackles, and storage chests."""
import itertools
import numpy as np
from mesh import (Mesh, X,Y,Z, CRANIUM, RUBBER, BLACK,BLUE,BRASS,NICKEL,BONE,OCHRE,IRON,RUST,
                  OLIVE,WALNUT,pi,tau,sin,cos)


def chains_far():
    return chains(True)


def chains(distant=False):
    m=Mesh()
    links=(8,4) if distant else (14,6)
    cuff=(12,4) if distant else (20,6)
    # Riveted backplate. Link planes alternate through the swivels.
    m.case(IRON,(1,0,17),(12.7,11.9,1.94),.79,BLUE,basis=[Y,Z,X])
    m.case(IRON,(2.12,0,17),(10.5,9.86,.39),.61,IRON,basis=[Y,Z,X])
    for y in (-4.5,4.5):
        for z in (13,21):
            m.rod(BLUE,(2.13,y,z),(2.98,y,z),.92,6)
            m.rod(IRON,(2.98,y,z),(3.29,y,z),.57,6)
    for sign in (-1,1):
        y=sign*2.35
        m.rod(IRON,(1.73,y,16.65),(4.7,y,16.65),.86)
        m.loop(BLUE,(4.73,y,15.77),1.57*X,2.04*Z,.57,*links)
        length=7 if sign<0 else 5
        for i in range(length):
            k=i/(length-1)
            side=Y if i%2==0 else np.array([.94,.34,0])
            x=5.1+.47*sin(pi*k)
            m.loop(BLUE if i==2 else IRON,(x,y+.4*sign*sin(k*4),12.2-i*4.52),
                   side*1.48, Z*2.85, .508,*links)
        z=12.2-(length-1)*4.52
        m.box(IRON,(5.1,y,z-3.59),(1.62,2.9,2.38))
        # Rigid cuffs have thick rims, hinge pins and a lock box.
        c=np.array((5.22,y+sign*.69,z-7.39))
        across=Y*.84 + X*sign*.54
        for d in (-.45,.45):
            m.loop(IRON,c+d*X,across*3.19,Z*3.49,.68,*cuff)
        m.rod(NICKEL,c+across*3.24-1.07*X,c+across*3.24+1.07*X,.74,8)
        m.case(BLUE,c-across*3.04,(2.3,2.24,3.61),.38,IRON)
        front=c-across*3.04+1.16*X
        m.rod(BRASS,front,front+.17*X,.69,10)
        m.rod(BLACK,front+.17*X,front+.215*X,.31,8)
    return m


def chest():
    m=Mesh()
    # Keep original boards and central markings. Follow the BSP lid and
    # corner seams, wrapping real angle stock around both ends.
    for s in (-1,1):
        m.box(IRON,(0,s*11.73,.13),(47.94,.64,.33))
        m.box(IRON,(0,s*12.09,-1.24),(47.64,.28,2.43))
        x=21.35*s
        m.case(IRON,(x,0,.29),(2.41,23.47,.62),.15,IRON)
        for y in (-10.1,-6.85,6.85,10.1):
            m.rod(BLUE,(x,y,.59),(x,y,.88),.43,7)
        for t in (-1,1):
            m.box(IRON,(x,12.16*t,-11.76),(2.41,.45,23.55))
            m.box(IRON,(s*24.07,11.18*t,-11.97),(.36,1.77,23.73))
            for z in (-1.14,-4.34,-19.49,-22.11):
                m.rod(IRON,(x,12.32*t,z),(x,12.73*t,z),.48,7)
            m.box(IRON,(s*24.19,t*4.23,-7.15),(.69,1.94,3.14))
            m.rod(BLUE,(24.56*s,4.23*t,-7.08),(25.2*s,4.23*t,-7.08),.58,8)
            m.rod(IRON,(24.92*s,t*4.23,-7.1),(25.2*s,t*4.23,-10.3),.42,8)
        m.rod(IRON,(25.2*s,-4.55,-10.3),(25.2*s,4.55,-10.3),.46,10)
        m.rod(WALNUT,(25.2*s,-3.17,-10.3),(25.2*s,3.17,-10.3),.65,10)
        m.box(IRON,(13*s,11.01,.27),(6.14,1.76,.64))
        m.rod(BLUE,(13*s-3.18,12.17,-1.56),(13*s+3.18,12.17,-1.56),.72,10)
    # Lower reinforcing rail and folding latch.
    for y in (-12.12,12.12):
        m.box(IRON,(0,y,-22.48),(47.87,.37,1.73))
    m.case(IRON,(0,-9.73,.22),(4,4.45,.52),.25,BLUE)
    m.box(IRON,(0,-12.43,-3.91),(3.89,.53,7.84))
    m.rod(BLUE,(-2.25,-12.78,-1.52),(2.25,-12.78,-1.52),.52)
    m.loop(BRASS,(0,-12.98,-5),1.08*X,1.64*Z,.33,14,5)
    m.case(BRASS,(0,-13.21,-7.14),(3.16,1.08,3),.32,IRON)
    m.rod(BLACK,(0,-13.75,-7),(0,-13.82,-7),.32,8)
    return m


def cell():
    m=Mesh()
    # Follow the two sloped stone triangles near the bedding, without
    # blocking the player or extending into the doorway.
    rng=np.random.default_rng(1943)
    for i in range(19):
        x,y = rng.uniform(-57,2),rng.uniform(-14,9)
        z=min(x+52,y+50)/16
        size=rng.uniform(.32,1.46)
        t = rng.uniform(0,tau)
        u,v=X*cos(t)+Y*sin(t),Y*cos(t)-X*sin(t)
        m.rod(IRON if i%4 else BLUE,(x,y,z-.16),(x+.1,y,z+size*.42),size,5,True,size*.38)
    # Loose chain and broken wall pin in the recess below the shackles.
    for j in range(5):
        x=-49+j*3.96
        z=min(x+52,55)/16+(.59 if j%2==0 else 1.21)
        side=Y if j%2==0 else .65*Y+.76*Z
        m.loop(RUST if j==1 else IRON,(x,6+.56*sin(j),z),X*2.68,side*1.53,.49,12,6)
    m.rod(IRON,(-54,1,.61),(-55,6,.58),.49)
    m.rod(BLUE,(-55,5.89,.59),(-55.12,6.69,.59),.94,6)
    return m


def surface_net(m, field, low, step):
    """One vertex per intersected cell, one quad per sign-changing grid edge.
    Interpolate the gradient for smooth lighting and split on MD3 batch limits.
    """
    inside = field < 0
    shape = tuple(n-1 for n in field.shape)
    corners = list(itertools.product(range(2), repeat=3))
    slices = {c: tuple(slice(i, i+size) for i,size in zip(c,shape)) for c in corners}
    active = np.logical_or.reduce([inside[slices[c]]!=inside[slices[0,0,0]] for c in corners[1:]])
    cells = np.argwhere(active)
    index = np.full(shape,-1,int)
    index[active] = np.arange(len(cells))
    points = np.zeros_like(cells,float)
    counts = np.zeros(len(cells),int)
    for axis in range(3):
        for c in corners:
            if c[axis]: continue
            end = list(c)
            end[axis]=1
            a,b=field[slices[c]][active],field[slices[tuple(end)]][active]
            hit = (a<0)!=(b<0)
            points[hit] += c
            points[hit,axis] += a[hit]/(a[hit]-b[hit])
            counts += hit
    points /= counts[:,None]
    normals=np.zeros_like(points)
    grad = np.stack(np.gradient(field),axis=3)
    for c in corners:
        weight = np.prod(np.where(np.asarray(c),points,1-points),axis=1)
        normals += grad[slices[c]][active] * weight[:,None]
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    points = low+(cells+points)*step
    faces=[]
    for axis in range(3):
        start,end = [slice(None)]*3,[slice(None)]*3
        start[axis],end[axis] = slice(0,-1),slice(1,None)
        hits = np.argwhere(inside[tuple(start)]!=inside[tuple(end)])
        u,v = np.eye(3,dtype=int)[[(axis+1)%3,(axis+2)%3]]
        quads=np.stack([index[tuple((hits-d).T)] for d in [u+v,v,0,u]],axis=1)
        assert np.min(quads)>=0
        flip=~inside[tuple(hits.T)]
        quads[flip]=quads[flip,::-1]
        faces.extend([quads[:,[0,1,2]],quads[:,[0,2,3]]])
    faces=np.concatenate(faces)
    # Split the large mesh into spatial bands. Keep shared edge normals.
    faces=faces[np.argsort(points[faces,2].mean(1))]
    uv = np.stack([.5+points[:,1]/23+points[:,0]*.013,.95-points[:,2]/20],axis=1)
    for start in range(0,len(faces),4600):
        f=faces[start:start+4600]
        ids,local=np.unique(f,return_inverse=True)
        m.add(CRANIUM,points[ids],normals[ids],uv[ids],local.reshape(-1,3))


def skull_far():
    return skull(True)


def skull(distant=False):
    """Construct a new cranium with orbital cavities, nasal aperture, an
    articulated-looking mandible and individual teeth. Front axis is +X.
    """
    m=Mesh()
    lo=np.array([-14.,-10.,-3.])
    step=1.21 if distant else .51
    x,y,z=np.mgrid[-14.:13.:step,-10.:10.1:step,-3.:21.:step]
    a=np.abs(y)
    def oval(dx,dy,dz,sx,sy,sz):
        return (np.sqrt(((x-dx)/sx)**2+((a-dy)/sy)**2+((z-dz)/sz)**2)-1)*min(sx,sy,sz)
    def blend(d,f,k):
        return np.minimum(d,f)-.25*k*np.maximum(0.,1.-np.abs(d-f)/k)**2
    d=oval(-3.24,0,9.25,9.02,7.05,7.46)
    # Forehead, frontal ridge, zygomatic arch, maxilla and nasal bridge.
    for v in [(2.52,0,10.43,4.7,6.2,5.84),(5.75,2.79,10.82,1.68,3.28,1.17),
              (3.33,4.59,6.32,3.71,2.08,1.81),(1.62,5.84,6.54,3.53,.86,.96),
              (5.02,0,5.07,3.04,4.04,2.78),(6.62,0,7.56,1.34,1.51,2.81),
              (4.71,0,3.24,2.99,3.27,1.15),(-.54,4.14,5.23,3.21,1.94,1.66)]:
        d=blend(d,oval(*v),.84)
    orbit=oval(6.29,3.03,8.68,3.95,2.31,2.0)
    aperture=oval(7.51,.36,6.05,2.05,.74,1.63)
    d=-blend(-d,orbit,.38)
    d=-blend(-d,aperture,.21)
    d=-blend(-d,oval(2.51,6.74,8.81,3.02,2.03,2.46),.55)
    # Side of the mandible continues into the temporal bone.
    d=blend(d,oval(1.05,4.32,2.77,1.58,.83,3.19),.58)
    d=blend(d,oval(3.38,3.53,.64,3.13,.96,1.13),.44)
    d=blend(d,oval(5.92,1.64,.34,1.48,1.96,.97),.46)
    surface_net(m,d,lo,step)
    # Recessed, unlit depths keep the sockets dark even in direct light.
    for s in (-1,1):
        m.rod(RUBBER,(2.64,s*3.05,8.65),(4.48,s*3.05,8.65),1.35,16,True,1.94)
        m.rod(IRON,(5.66,s*.32,6.13),(6.86,s*.32,6.13),.37,10,True,.69)
    for i in range(12):
        a=(i+.5)*pi/12
        for j in range(2):
            t=sin(a)
            c=(4.89+(2.6-.48*j)*t,(3.09-.19*j)*cos(a),2.21-1.11*j)
            size=(.77,.78,1.17 if not j else .96)
            if distant:
                m.box(CRANIUM,c,size)
            else:
                m.case(CRANIUM,c,size,.165)
    # Reproduce the original relaxed forward tilt and keep the lower jaw seated.
    t=.075
    m.transform(np.array([[cos(t),0,sin(t)],[0,1,0],[-sin(t),0,cos(t)]]),np.array([-.77,0,.42]))
    m.shadow((-.54,0,.11),9.14,5.84,22)
    return m
