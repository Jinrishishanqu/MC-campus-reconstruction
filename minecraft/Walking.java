import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.phys.AABB;

/** Offline cardinal walking tests. The y of a point is the first air cell.
 * A bottom slab lowers actual feet by 1/2. Check vanilla collision boxes
 * on the edge approached, including rotated stairs and open door leaves. */
class Walking extends Campus {
    record Point(int x,int y,int z) {
        Point move(int dx,int dy,int dz) { return new Point(x+dx,y+dy,z+dz); }
    }
    static final AABB[][] shapes=new AABB[65536][];
    static final Set<Point> closed=new HashSet<>();
    static AABB[] boxes(int x,int y,int z) {
        int k=Architecture.exact(x,y,z);
        if(shapes[k]==null) shapes[k]=Architecture.base(k)
            .getCollisionShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO).toAabbs().toArray(AABB[]::new);
        return shapes[k];
    }
    // Sweep from the column centre to one edge. The 0.6-wide player clears
    // open hinges along the passage, but cannot walk sideways through a leaf.
    static boolean empty(int x,int y,int z,int dx,int dz) {
        int b=get(x,y,z);
        if(b==0)return true;
        if(!blocks.get(b).endsWith("_door") || closed.contains(new Point(x,y,z)))return false;
        if(!Architecture.state(x,y,z).getValue(DoorBlock.OPEN))return false;
        for(var box:boxes(x,y,z))
            if(box.intersects(dx<0?0:.2,0,dz<0?0:.2,dx>0?1:.8,1,dz>0?1:.8))return false;
        return true;
    }
    static boolean slab(int x,int y,int z) {
        return blocks.get(get(x,y,z)).endsWith("_slab")
            && Architecture.state(x,y,z).getValue(SlabBlock.TYPE)==SlabType.BOTTOM;
    }
    static boolean walk(int x,int y,int z) {
        int b=get(x,y-1,z);
        if(b==0 || b==WATER)return false;
        // Exclude desks, seats, frames and sills. Door thresholds are rank 210.
        if(Architecture.grade(x,y-1,z)==190)return false;
        boolean half=slab(x,y-1,z);
        if(half && Architecture.grade(x,y-1,z)>=132)return false;
        if(!half && !Architecture.support(b) && !blocks.get(b).endsWith("_stairs"))return false;
        return empty(x,y,z,0,0) && empty(x,y+1,z,0,0);
    }
    // A camera between two desk rows may be standing on the right floor
    // but trapped in a one-cell pocket. Prefer an adjacent accessible aisle.
    static boolean exit(Point from) {
        if(!walk(from.x,from.y,from.z))return false;
        var found=new HashSet<Point>();
        var queue=new ArrayDeque<Point>();
        found.add(from);queue.add(from);
        while(!queue.isEmpty()) {
            var a=queue.remove();
            for(int d=0;d<4;d++)for(int h=-1;h<=1;h++) {
                var b=a.move(DX[d],h,DZ[d]);
                if(found.contains(b) || !walk(b.x,b.y,b.z) || cost(a,b)!=0)continue;
                if(Math.abs(b.x-from.x)+Math.abs(b.z-from.z)>=4)return true;
                found.add(b);queue.add(b);
            }
        }
        return false;
    }
    // A sideways, upside-down or corner stair can present a full riser.
    static boolean firstTread(Point high,int dx,int dz) {
        if(!blocks.get(get(high.x,high.y-1,high.z)).endsWith("_stairs"))return false;
        for(var box:boxes(high.x,high.y-1,high.z))
            if(box.intersects(dx<0?0:dx>0?.99:.2,.5,dz<0?0:dz>0?.99:.2,
                              dx<0?.01:dx>0?1:.8,1,dz<0?.01:dz>0?1:.8))return false;
        return true;
    }
    /** -1 blocked, 0 ordinary bidirectional step, 1 full-block rise in
     * either direction. Use only for four-neighbours, no diagonal cuts. */
    static int cost(Point a,Point b) {
        int dx=b.x-a.x,dz=b.z-a.z;
        for(int h=0;h<2;h++)
            if(!empty(a.x,a.y+h,a.z,dx,dz) || !empty(b.x,b.y+h,b.z,-dx,-dz))return -1;
        if(a.y==b.y)return 0;
        Point lo=a.y<b.y?a:b, hi=lo==a?b:a;
        if(get(lo.x,lo.y+2,lo.z)!=0)return -1;
        int change=2*(hi.y-lo.y)+(slab(lo.x,lo.y-1,lo.z)?1:0)-(slab(hi.x,hi.y-1,hi.z)?1:0);
        if(change>2)return -1;
        return change<=1 || firstTread(hi,lo.x-hi.x,lo.z-hi.z)?0:1;
    }

    record Visit(Point at,int jumps,int steps,Visit prev) implements Comparable<Visit> {
        public int compareTo(Visit v) {
            return jumps!=v.jumps?Integer.compare(jumps,v.jumps):Integer.compare(steps,v.steps);
        }
    }
    record Bounds(int x0,int x1,int y0,int y1,int z0,int z1) {
        static Bounds around(Collection<Point> group,int r,int h) {
            var x=group.stream().mapToInt(Point::x).summaryStatistics();
            var y=group.stream().mapToInt(Point::y).summaryStatistics();
            var z=group.stream().mapToInt(Point::z).summaryStatistics();
            return new Bounds(x.getMin()-r,x.getMax()+r,y.getMin()-h,y.getMax()+h,z.getMin()-r,z.getMax()+r);
        }
        boolean contains(Point p) {
            return p.x>=x0 && p.x<=x1 && p.y>=y0 && p.y<=y1 && p.z>=z0 && p.z<=z1;
        }
    }
    // Local multi-target search. Minimise full risers first, then distance.
    static Map<Point,Visit> paths(Point start,Collection<Point> goals,Bounds bounds) {
        return paths(start,goals,bounds,null);
    }
    static Map<Point,Visit> paths(Point start,Collection<Point> goals,Bounds bounds,java.util.function.Predicate<Point> corridor) {
        var left=new HashSet<>(goals);
        var best=new HashMap<Point,Visit>();
        if(!walk(start.x,start.y,start.z))return best;
        var q=new PriorityQueue<Visit>();
        var root=new Visit(start,0,0,null);
        q.add(root);best.put(start,root);
        while(!q.isEmpty() && !left.isEmpty()) {
            var v=q.remove();
            if(best.get(v.at)!=v)continue;
            left.remove(v.at);
            for(int d=0;d<4;d++)for(int dy=-1;dy<=1;dy++) {
                var p=v.at.move(DX[d],dy,DZ[d]);
                if(!bounds.contains(p) || (corridor!=null && !corridor.test(p)) ||
                   !walk(p.x,p.y,p.z))continue;
                int turn=cost(v.at,p);
                if(turn<0)continue;
                var child=new Visit(p,v.jumps+turn,v.steps+1,v);
                var old=best.get(p);
                if(old==null || child.compareTo(old)<0) {
                    best.put(p,child);q.add(child);
                }
            }
        }
        return best;
    }
}
