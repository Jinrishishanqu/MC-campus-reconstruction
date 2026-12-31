import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.phys.AABB;

/** Second check on the decoded save. Do not use the converter's surface
 * classification, search graph, or stair-facing heuristics here. */
final class PassageAudit {
    static final double R=.30, HEIGHT=1.8, EPS=1e-7;
    record Cell(int x,int y,int z) {}
    record Stop(String from,String to,int index,Cell cell) {}
    record Interval(double start,double end,double height,boolean floor) {}
    record Crossing(double rise,double clear,int intervals) {}
    final TeachingSections teaching;
    record Journey(String wing,String level,String bay,List<Cell> points) {}
    final List<Journey> classes=new ArrayList<>();
    final List<Stop> stops=new ArrayList<>();
    final Map<Cell,BlockState[]> columns=new HashMap<>();
    final Map<Long,List<Cell>> byChunk=new HashMap<>();
    // Extent of the north-up comparison plan, in half-metre blocks.
    static final int X=-2286,Z=-2884,W=225,H=107;
    final int[] cutY=new int[2];
    final char[][] cuts=new char[2][W*H];
    void register(Cell c) {
        if(columns.putIfAbsent(c,new BlockState[5])==null)
            byChunk.computeIfAbsent(Check.key(c.x>>4,c.z>>4),k->new ArrayList<>()).add(c);
    }
    PassageAudit(Path base)throws IOException {
        teaching=new TeachingSections(base);
        for(var row:Stored.rows(base.resolve("class-paths.tsv"))) {
            var path=new ArrayList<Cell>();
            for(var step:row[3].split(" ")) {
                String[] xyz=step.split(",");
                Cell p=new Cell(Integer.parseInt(xyz[0]),Integer.parseInt(xyz[1]),Integer.parseInt(xyz[2]));
                path.add(p);
                register(p);
            }
            classes.add(new Journey(row[0],row[1],row[2],path));
        }
        for(var a:Stored.rows(base.resolve("footsteps.tsv"))) {
            Cell c=new Cell(Integer.parseInt(a[3]),Integer.parseInt(a[4]),Integer.parseInt(a[5]));
            stops.add(new Stop(a[0],a[1],Integer.parseInt(a[2]),c));
            register(c);
        }
        for(var s:stops) {
            if(s.from.equals("MineEntry") && s.index==0)cutY[0]=s.cell.y+1;
            if(s.from.equals("MineCorridor") && s.index==0)cutY[1]=s.cell.y+1;
        }
        Check.require(cutY[1]>cutY[0] && cutY[0]>0,"Missing mine floor heights");
    }
    static BlockState at(LevelChunkSection[] parts,int x,int y,int z) {
        return parts[(y+64)>>4].getBlockState(x&15,y&15,z&15);
    }
    static char symbol(BlockState s) {
        if(s.isAir())return '.';
        if(s.getBlock() instanceof DoorBlock)return 'D';
        if(s.getBlock().getDescriptionId().contains("glass"))return 'G';
        if(s.getBlock() instanceof StairBlock || s.getBlock() instanceof SlabBlock)return 'S';
        return '#';
    }
    // Workers only write to their own chunk. Read arrays after all jobs join.
    void capture(int cx,int cz,LevelChunkSection[] parts) {
        teaching.capture(cx,cz,parts);
        var cells=byChunk.get(Check.key(cx,cz));
        if(cells!=null)for(Cell c:cells) {
            var dst=columns.get(c);
            for(int i=0;i<dst.length;i++)dst[i]=at(parts,c.x,c.y+i-1,c.z);
        }
        int x0=cx*16,z0=cz*16;
        if(x0>=X+W || z0>=Z+H || x0+16<=X || z0+16<=Z)return;
        for(int l=0;l<2;l++)
            for(int z=Math.max(Z,z0);z<Math.min(Z+H,z0+16);z++)
                for(int x=Math.max(X,x0);x<Math.min(X+W,x0+16);x++)
                    cuts[l][(z-Z)*W+x-X]=symbol(at(parts,x,cutY[l],z));
    }
    // During one cardinal move the player's footprint only touches the two
    // route columns. Split the segment where either edge meets a collision box.
    enum Scenario { SAVED, CLOSED_DOORS, SOLID_STEPS }
    Crossing test(Cell a,Cell b,Scenario scenario) {
        int dx=b.x-a.x,dz=b.z-a.z;
        Check.require(Math.abs(dx)+Math.abs(dz)==1,b);
        boolean eastWest=dx!=0;
        double axis=(eastWest?a.x:a.z)+.5, lateral=(eastWest?a.z:a.x)+.5;
        int sign=dx+dz;
        var points=new TreeSet<Double>(List.of(0.,1.));
        var spans=new ArrayList<Interval>();
        for(Cell c:List.of(a,b)) {
            BlockState[] blocks=columns.get(c);
            for(int i=0;i<blocks.length;i++) {
                Check.require(blocks[i]!=null,c);
                // Counterexamples change only the local shape passed to the test.
                var state=blocks[i];
                if(scenario==Scenario.CLOSED_DOORS && state.getBlock() instanceof DoorBlock)
                    state=state.setValue(DoorBlock.OPEN,false);
                if(scenario==Scenario.SOLID_STEPS && i==0 && state.getBlock() instanceof StairBlock)
                    state=Blocks.STONE.defaultBlockState();
                var shape=state.getCollisionShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO);
                for(AABB box:shape.toAabbs()) {
                    var w=box.move(c.x,c.y+i-1,c.z);
                    if((eastWest?w.minZ:w.minX)>=lateral+R-EPS ||
                       (eastWest?w.maxZ:w.maxX)<=lateral-R+EPS)continue;
                    double u=((eastWest?w.minX:w.minZ)-axis)*sign;
                    double v=((eastWest?w.maxX:w.maxZ)-axis)*sign;
                    double lo=Math.max(0,Math.min(u,v)-R),hi=Math.min(1,Math.max(u,v)+R);
                    if(hi-lo<EPS)continue;
                    points.add(lo);points.add(hi);
                    spans.add(new Interval(lo,hi,i==0?w.maxY:w.minY,i==0));
                }
            }
        }
        double last=0,priorFeet=0,priorHead=0,clear=10,rise=0;
        int checks=0;
        for(double next:points) {
            if(next-last<EPS)continue;
            double t=(last+next)/2,feet=Double.NEGATIVE_INFINITY,head=Math.min(a.y,b.y)+4;
            for(var s:spans)if(t>s.start && t<s.end) {
                if(s.floor)feet=Math.max(feet,s.height);
                else head=Math.min(head,s.height);
            }
            Check.require(Double.isFinite(feet),b);
            clear=Math.min(clear,head-feet);
            if(checks>0) {
                rise=Math.max(rise,Math.abs(feet-priorFeet));
                // Room to stand upright through the change in elevation,
                // in either direction, including underneath the return flight.
                clear=Math.min(clear,Math.min(head,priorHead)-Math.max(feet,priorFeet));
            }
            last=next;priorFeet=feet;priorHead=head;checks++;
        }
        Check.require(checks>0,b);
        return new Crossing(rise,clear,checks);
    }
    // Shared corridors account for most steps. Sweep each directed move
    // once, then record the limiting stride and headroom for every classroom.
    record Move(Cell a,Cell b) {}
    void inspectClasses(Path base)throws IOException {
        var checked=new HashMap<Move,Crossing>();
        int total=0;
        try(var f=Files.newBufferedWriter(base.resolve("class-clearance.tsv"))) {
            f.write("wing\tfloor\tbay\tsteps\tmax_step\tclear_height_capped\n");
            for(var route:classes) {
                var cells=route.points;
                double rise=0,head=10;
                for(int j=1;j<cells.size();j++) {
                    var m=new Move(cells.get(j-1),cells.get(j));
                    var c=checked.computeIfAbsent(m,d->test(d.a,d.b,Scenario.SAVED));
                    Check.require(c.rise<=.6+EPS && c.clear>=HEIGHT-EPS,
                        route.wing+route.level+" bay "+route.bay+" "+m+" "+c);
                    rise=Math.max(c.rise,rise);head=Math.min(c.clear,head);total++;
                }
                f.write(route.wing+"\t"+route.level+"\t"+route.bay+"\t"+(cells.size()-1)+"\t"+rise+"\t"+head+"\n");
            }
        }
        System.out.printf("Classrooms: %d, %d transitions, %d distinct moves.%n",classes.size(),total,checked.size());
    }
    void finish(Path base)throws IOException {
        inspectClasses(base);
        teaching.write(base);
        var log=new ArrayList<String>();
        log.add("from\tto\tindex\tmax_step\tclear_height_capped\tintervals\tclosed_blocks\tsolid_riser");
        var doors=new TreeSet<String>();
        var stairs=new TreeSet<String>();
        Stop last=null;
        int intervals=0;
        for(Stop s:stops) {
            if(s.index>0) {
                Check.require(last!=null && last.index==s.index-1 && last.from.equals(s.from) &&
                              last.to.equals(s.to),s);
                var c=test(last.cell,s.cell,Scenario.SAVED);
                Check.require(c.rise<=.6+EPS && c.clear>=HEIGHT-EPS,
                              s+" rise "+c.rise+" headroom "+c.clear);
                boolean denied=test(last.cell,s.cell,Scenario.CLOSED_DOORS).clear<HEIGHT-EPS;
                boolean high=test(last.cell,s.cell,Scenario.SOLID_STEPS).rise>.6+EPS;
                if(denied)doors.add(s.to);
                if(high)stairs.add(s.to);
                intervals+=c.intervals;
                log.add(s.from+"\t"+s.to+"\t"+s.index+"\t"+c.rise+"\t"+c.clear+"\t"+c.intervals+
                        "\t"+(denied?1:0)+"\t"+(high?1:0));
            }
            last=s;
        }
        Check.require(intervals>0,"Empty tracks");
        Check.require(doors.containsAll(Set.of("MineEntry","Mine218","Mine223","PeachLounge")),doors);
        Check.require(stairs.containsAll(Set.of("MineLanding","MineUpper")),stairs);
        System.out.println("Door and stair counterexamples: "+doors+" "+stairs);
        var plan=new ArrayList<String>();
        plan.add("level\ty\tx\tz\tcells");
        for(int l=0;l<2;l++)for(int row=0;row<H;row++) {
            String cells=new String(cuts[l],row*W,W);
            Check.require(cells.indexOf(0)<0,"Missing horizontal section "+row);
            plan.add((l+1)+"\t"+cutY[l]+"\t"+X+"\t"+(Z+row)+"\t"+cells);
        }
        Files.write(base.resolve("clearance.tsv"),log);
        Files.write(base.resolve("slices.tsv"),plan);
        System.out.printf("Swept %d transitions, %d subintervals. Sections at Y=%d and Y=%d.%n",
                          log.size()-1,intervals,cutY[0],cutY[1]);
    }
}
