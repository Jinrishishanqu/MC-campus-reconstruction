import java.util.HashMap;
import static java.lang.Math.*;

/** Local projected coverage for repeating window bays. Accumulate the union
 * of sample masks, so splitting a rectangle into more triangles gives no
 * additional votes. Only one material and instance are buffered at a time. */
final class Details extends Campus {
    record Hit(int x,int y,int z,int axis) {}
    private final HashMap<Hit,Integer> coverage=new HashMap<>();
    long windows, edges, tops;

    static boolean window(String family) {
        return switch(family) {
            case "window","mineframe","academicwindow" -> true;
            default -> false;
        };
    }

    void raster(double[] v,int a,int b,int c,int k,int i,int j,double inv) {
        double x=v[a+i],y=v[a+j],z=v[a+k];
        double bx=v[b+i],by=v[b+j],cx=v[c+i],cy=v[c+j];
        double dx=bx-x,dy=by-y,ex=cx-x,ey=cy-y;
        int lo=(int)floor(min(y,min(by,cy))*3), hi=(int)floor(max(y,max(by,cy))*3);
        int left=(int)floor(min(x,min(bx,cx))*3),right=(int)floor(max(x,max(bx,cx))*3);
        for(int r=lo;r<=hi;r++) {
            double ry=(r+.5)/3-y;
            for(int s=left;s<=right;s++) {
                double rx=(s+.5)/3-x;
                double u=(rx*ey-ry*ex)*inv,w=(dx*ry-dy*rx)*inv;
                if (u<-.000001 || w<-.000001 || u+w>1.000001) continue;
                int h=(int)floor(z+(v[b+k]-z)*u+(v[c+k]-z)*w-(k==1?.5:0));
                int f=floorDiv(s,3),g=floorDiv(r,3);
                Hit hit=switch(k) {
                    case 0 -> new Hit(h,f,g,k);
                    case 1 -> new Hit(g,h,f,k);
                    default -> new Hit(f,g,h,k);
                };
                int bit=1<<(floorMod(s,3)+3*floorMod(r,3));
                coverage.merge(hit,bit,(m,n)->m|n);
            }
        }
    }

    void flush(Paint paint) {
        boolean pane=(paint.code()>>8)==145;
        for(var e:coverage.entrySet()) {
            Hit h=e.getKey();
            int mask=e.getValue(),n=Integer.bitCount(mask);
            boolean centre=(mask&16)!=0;
            // Do not inflate a thin upright or cover an adjacent doorway.
            // At horizontal sills allow a little overhang. For transparent
            // areas require at least four samples or the original centre.
            if(!centre && n<(h.axis==1 && !pane ? 3 : 4)) continue;
            if(!centre) edges++;
            int score=(pane?141:122)+n;
            int code=(score<<8)|(paint.code()&255);
            var chunk=ensure(h.x,h.z);
            int col=column(h.x,h.z),old=chunk.get(col,h.y);
            // Stable tie even when two projected faces meet at an edge.
            if(old<code) chunk.set(col,h.y,code);
        }
        coverage.clear();
    }

    // Desk tops are 0.7–0.82 m above their local floor. One full block
    // plus a bottom slab represents 0.75 m, versus 1 m with two cubes.
    static String tabletop(String family,String name) {
        return switch(family) {
            case "deskbank" -> switch(name) {
                case "vintagedesk" -> "oak_slab";
                case "conference","lectern" -> "spruce_slab";
                case "pearl" -> "smooth_quartz_slab";
                default -> null;
            };
            case "clubtable" -> switch(name) {
                case "armchair" -> "dark_oak_slab";
                case "laminate" -> "birch_slab";
                default -> null;
            };
            case "minepair" -> name.equals("minedesk") ? "birch_slab" : null;
            case "meeting","minereport" -> name.equals("walnut") ? "spruce_slab" :
                              name.equals("minedesk") ? "birch_slab" : null;
            case "libdesk" -> name.equals("warmoak") ? "oak_slab" :
                              name.equals("paleoak") ? "birch_slab" : null;
            case "geotable","mineoffice" -> name.equals("paleoak") ? "birch_slab" : null;
            case "alumnistation" -> name.equals("bdesk") ? "spruce_slab" : null;
            case "meal" -> name.equals("hearth") ? "smooth_quartz_slab" : null;
            default -> null;
        };
    }

    boolean top(double[] v,int a,int b,int c,double floor,Paint slab) {
        double lo=min(v[a+1],min(v[b+1],v[c+1]))-floor;
        double hi=max(v[a+1],max(v[b+1],v[c+1]))-floor;
        if(lo<1.29 || hi>1.71) return false;
        if(hi-lo>.01) return true; // skip edges of this thin board
        double old=v[a+1],oldB=v[b+1],oldC=v[c+1];
        v[a+1]=v[b+1]=v[c+1]=round(floor)+2.;
        face(v,a,b,c,slab);
        v[a+1]=old; v[b+1]=oldB; v[c+1]=oldC;
        tops++;
        return true;
    }
}
