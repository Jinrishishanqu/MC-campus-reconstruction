"""Shared subdivision for adjoining ground materials.

Adjacent patches must see identical height samples along a common edge.
Clipping an independent grid starting at each patch's bounds puts vertices
on one side of a slope without matching vertices on the other side.
"""
import numpy as np
import shapely as sh


class Cells:
    def __init__(self,bounds,fine,stairs):
        x0,y0,x1,y1=bounds
        groups=[]
        def split(size,xy):
            corners=xy[:,None,:]+size*np.array([[0,0],[1,0],[1,1],[0,1]])
            cells=sh.polygons(corners)
            if size==.5:
                groups.append(cells)
                return
            mask=sh.intersects(fine if size==32 else stairs,cells)
            big=corners[~mask]
            if len(big):
                # Mark just the edges shared with subcells. On a 32 m cell,
                # also insert nodes every 8 m along ordinary outer edges.
                edges=sh.linestrings(np.stack((big,np.roll(big,-1,axis=1)),axis=2))
                # A shared corner is not a shared edge.
                left=sh.line_interpolate_point(edges,.5,normalized=True)
                zone=sh.union_all(cells[mask])
                sh.prepare(zone)
                small=sh.intersects(zone,left)
                for flags in np.unique(small,axis=0):
                    rings=big[np.all(small==flags,axis=1)]
                    segments=[]
                    for i,sub in enumerate(flags):
                        n=8 if sub else max(1,int(size/8))
                        a,b=rings[:,i,None],rings[:,(i+1)%4,None]
                        segments.append(a+(b-a)*np.arange(n)[None,:,None]/n)
                    groups.append(sh.polygons(np.concatenate(segments,axis=1)))
            if mask.any():
                dx,dy=np.meshgrid(np.arange(8),np.arange(8))
                add=np.column_stack((dx.ravel(),dy.ravel()))*(size/8)
                split(size/8,(xy[mask,None,:]+add).reshape(-1,2))
        X,Y=np.meshgrid(np.arange(x0//32*32,x1,32),np.arange(y0//32*32,y1,32))
        split(32,np.c_[X.ravel(),Y.ravel()])
        self.tree=sh.STRtree(np.concatenate(groups))

    def pieces(self,area):
        sh.prepare(area)
        cells=self.tree.geometries[self.tree.query(area,predicate='intersects')]
        # The detailed landings add thousands of interior cells. Intersecting
        # each with the whole road network is unnecessary for cells covered
        # by a single material. Keep all their shared boundary vertices.
        whole=sh.contains_properly(area,cells)
        cut=cells[~whole]
        if len(cut)>160 and sh.get_num_coordinates(area)>1400:
            # Each 32/4/.5 m cell belongs to one 128 m tile. Cut with a
            # margin to avoid introducing vertices into the mesh at tile
            # edges. Dense paths are much cheaper to clip from nearby parts.
            tiles,ids=np.unique(np.floor(sh.bounds(cut)[:,:2]/128),axis=0,return_inverse=True)
            x,y=(tiles*128).T
            neighbourhood=sh.intersection(sh.box(x-1,y-1,x+129,y+129),area)
            shapes=neighbourhood[ids.ravel()]
        else:shapes=area
        items=sh.get_parts(sh.intersection(cut,shapes))
        return np.concatenate([cells[whole],items[sh.area(items)>1.e-8]])
