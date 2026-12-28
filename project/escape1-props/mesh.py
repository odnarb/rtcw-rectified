"""Small static MD3 authoring toolkit. All lengths are ioRTCW world units."""
import math
from math import sin, cos, tau, pi, sqrt
from struct import pack
import numpy as np

BLACK, BLUE, BRASS, NICKEL, BONE, OCHRE, RUBBER, RED, OAK, WALNUT, OLIVE, IRON, PAPER, LETTER, LINEN, RUST = range(16)
SHADOW, CRANIUM = -1, -2
X, Y, Z = np.eye(3)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-8)


def axes(n):
    n = unit(np.array(n, float))
    u = unit(np.cross(Z if abs(n[2]) < .94 else Y, n))
    return u, np.cross(n, u), n


def coord(tile, u, v):
    # Pad the edges of the sixteen material patches to protect the mip chain.
    return ((tile % 4 + .065 + .87*u)/4, (tile//4 + .065 + .87*v)/4)


class Mesh:
    def __init__(self):
        self.parts = []
        self.batch = {}
        self.origin = np.zeros(3)

    def add(self, tile, pts, normals, uv, tris):
        shader = {SHADOW:'shade', CRANIUM:'bone'}.get(tile,'finish')
        if shader not in self.batch or len(self.batch[shader][0]) + len(pts) > 3850 or len(self.batch[shader][1]) + len(tris) > 7600:
            self.batch[shader] = ([], [])
            self.parts.append((shader, *self.batch[shader]))
        verts, indexes = self.batch[shader]
        base = len(verts)
        for p, n, st in zip(pts, normals, uv, strict=True):
            verts.append((p+self.origin, n, st if tile==CRANIUM else coord(max(tile, 0), *st)))
        # The engine's front faces have clockwise winding.
        indexes.extend((base+a, base+c, base+b) for a,b,c in tris)

    def face(self, tile, pts, normal=None, uv=None):
        pts = np.asarray(pts, float)
        n = unit(np.cross(pts[1]-pts[0], pts[2]-pts[0]))
        if uv is None:
            if len(pts) == 4:
                uv = [(0,1), (1,1), (1,0), (0,0)]
            else:
                uv = [(.5+.49*cos(tau*i/len(pts)), .5+.49*sin(tau*i/len(pts))) for i in range(len(pts))]
        if normal is not None and np.dot(n,normal) < 0:
            pts, n, uv = pts[::-1], -n, uv[::-1]
        self.add(tile, pts, [n]*len(pts), uv, [(0,i,i+1) for i in range(1,len(pts)-1)])

    def box(self, tile, center, size, basis=None):
        c = np.array(center, float)
        half = np.asarray(size)[:,None] * (.5 * (np.eye(3) if basis is None else np.asarray(basis)))
        for i in range(3):
            a,b,h = half[i],half[(i+1)%3],half[(i+2)%3]
            for sign in (-1,1):
                p = c+sign*h
                self.face(tile, [p-a-b,p+a-b,p+a+b,p-a+b], sign*h)

    def case(self, tile, center, size, bevel=.25, trim=None, basis=None):
        # Chamfered corners, plus a narrow rolled bevel on each horizontal edge.
        a,b,h = np.asarray(size)*.5
        r = min(bevel, .45*a, .45*b)
        d = min(.38*r, .49*h)
        axis = np.eye(3) if basis is None else np.asarray(basis)
        def outline(z, inset):
            x,y = a-inset,b-inset
            t = r-.5*inset
            return np.asarray([(-x+t,-y,z),(x-t,-y,z),(x,-y+t,z),(x,y-t,z),
                               (x-t,y,z),(-x+t,y,z),(-x,y-t,z),(-x,-y+t,z)]) @ axis + center
        rings = [outline(-h,d), outline(-h+d,0), outline(h-d,0), outline(h,d)]
        # Project end-cap UVs from local XY for uninterrupted grain.
        for pts, sign in [(rings[0],-1),(rings[-1],1)]:
            local = (pts-center) @ axis.T
            self.face(tile, pts, sign*axis[2], [(.5+x/(2*a),.5-y/(2*b)) for x,y,_ in local])
        for j,(p,q) in enumerate(zip(rings,rings[1:])):
            for i in range(8):
                self.face(trim if trim is not None and j!=1 else tile,[p[i-1],p[i],q[i],q[i-1]])

    def rod(self, tile, a, b, radius, count=10, caps=True, end_radius=None):
        a,b = np.array(a,float),np.array(b,float)
        u,v,w = axes(b-a)
        r = radius if end_radius is None else end_radius
        ring = [cos(tau*i/count)*u+sin(tau*i/count)*v for i in range(count)]
        start,end = [a+radius*o for o in ring],[b+r*o for o in ring]
        if caps:
            self.face(tile,start,-w)
            self.face(tile,end,w)
        uv = [(i/count,t) for t in (1,0) for i in range(count+1)]
        tris=[]
        k = count+1
        for i in range(count):
            tris += [(i,i+1,k+i+1),(i,k+i+1,k+i)]
        norm = [unit(o+w*(radius-r)/np.linalg.norm(b-a)) for o in ring]
        self.add(tile,start+start[:1]+end+end[:1],(norm+norm[:1])*2,uv,tris)

    def loop(self, tile, center, u, v, wire, count=16, sides=6, span=tau):
        # Elliptical, round-section rings. Parallel tangents at a U-bend make
        # them useful for bail handles and shackle arches as well as links.
        c,u,v = np.asarray(center),np.asarray(u),np.asarray(v)
        normal = unit(np.cross(u,v))
        pts,norm,uv,tris = [],[],[],[]
        for i in range(count+1):
            t = span*i/count
            radial = unit(np.cross(-sin(t)*u+cos(t)*v,normal))
            mid = c+cos(t)*u+sin(t)*v
            for j in range(sides+1):
                s = j*tau/sides
                out = cos(s)*radial + sin(s)*normal
                pts.append(mid+wire*out)
                norm.append(out)
                uv.append((i/count,j/sides))
                if i<count and j<sides:
                    a = len(pts)-1
                    b = a+sides+1
                    tris.extend([(a,b,b+1),(a,b+1,a+1)])
        self.add(tile,pts,norm,uv,tris)

    def shadow(self, center, width, depth, count=18):
        c = np.asarray(center)
        for j,scale in enumerate((1,.83,.67,.50)):
            self.face(SHADOW,[c + (scale*width*cos(tau*i/count),scale*depth*sin(tau*i/count),.016*j)
                              for i in range(count)], Z)

    def transform(self, matrix, translation):
        for _,verts,_ in self.parts:
            for i,(p,n,uv) in enumerate(verts):
                verts[i] = (matrix @ p+translation,unit(matrix @ n),uv)

    def encode(self, name):
        """Write one frame, no tags. Split before the stricter SP draw limits."""
        result, bounds = [],[]
        for j,(shader,verts,tris) in enumerate(self.parts):
            assert 0 < len(verts) < 4000 and len(tris)*3 < 24000
            xyz,st = [],[]
            for p,n,uv in verts:
                q = np.rint(p*64).astype(int)
                assert np.all(np.abs(q)<32768) and abs(np.linalg.norm(n)-1)<.01
                bounds.append(q/64)
                lat = round(math.atan2(n[1],n[0])*255/tau) % 256
                lng = round(math.acos(np.clip(n[2],-1,1))*255/tau)
                xyz.append(pack('<3hH',*q,(lat<<8)|lng))
                st.append(pack('<2f',*uv))
            # Quantization may collapse a bevel on a tiny key. Drop zero-area faces.
            tri = np.asarray(tris)
            xyzs = np.asarray(bounds[-len(verts):])
            p,q,r = xyzs[tri].transpose(1,0,2)
            tri = tri[np.any(np.cross(q-p,r-p),axis=1)]
            offsets = [108,108+12*len(tri)]
            offsets += [offsets[-1]+68,offsets[-1]+68+8*len(verts)]
            offsets.append(offsets[-1]+8*len(verts))
            part = pack('<4s64s10i', b'IDP3',f'{shader}{j:02d}'.encode(),0,1,1,len(verts),len(tri),*offsets)
            part += tri.astype('<i4').tobytes() + pack('<64si',('e1props/'+shader).encode(),0)
            part += b''.join(st)+b''.join(xyz)
            assert len(part) == offsets[-1]
            result.append(part)
        assert 0<len(result)<=32
        lo,hi = np.min(bounds,0), np.max(bounds,0)
        center = (lo+hi)/2
        radius = np.linalg.norm(hi-center)
        frame = pack('<10f16s',*lo,*hi,*center,radius,b'still')
        data = b''.join(result)
        return pack('<4sI64s9i',b'IDP3',15,(name+'.md3').encode(),0,1,0,len(result),0,108,164,164,164+len(data))+frame+data
