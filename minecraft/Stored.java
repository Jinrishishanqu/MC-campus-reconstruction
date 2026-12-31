import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.LongAdder;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.chunk.LevelChunkSection;

/** Location checks against the actual region sections, independent of the
 * counts and of the in-memory block grid used by route planning. */
final class Stored {
    static final Map<Long,List<Probe>> requested=new HashMap<>();
    static final LongAdder read=new LongAdder();
    static int doorLeaves,steps,gold;
    static int northEntry=Integer.MIN_VALUE,mostSoutherlyGold=Integer.MIN_VALUE;
    static Direction direction(int facing) {
        return switch(facing) {
            case 0 -> Direction.NORTH;
            case 1 -> Direction.EAST;
            case 2 -> Direction.SOUTH;
            case 3 -> Direction.WEST;
            default -> throw new IllegalArgumentException("rotation "+facing);
        };
    }
    record Probe(String kind,int x,int y,int z,String material,int facing,int side) {
        void add() {
            requested.computeIfAbsent(Check.key(x>>4,z>>4),k->new ArrayList<>()).add(this);
        }
        BlockState at(LevelChunkSection[] parts,int h) {
            return parts[(h+64)>>4].getBlockState(x&15,h&15,z&15);
        }
        void check(LevelChunkSection[] parts) {
            var s=at(parts,y);
            Check.require(BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath().equals(material),this);
            if(kind.equals("step")) {
                for(int j=1;j<=2;j++) {
                    var space=at(parts,y+j);
                    Check.require(space.isAir() || (space.getBlock() instanceof DoorBlock &&
                            space.getValue(DoorBlock.OPEN)),this);
                }
            }
            if(kind.equals("door")) {
                var upper=at(parts,y+1);
                Check.require(s.getValue(DoorBlock.HALF)==DoubleBlockHalf.LOWER &&
                        s.getValue(DoorBlock.FACING)==direction(facing) && s.getValue(DoorBlock.OPEN) &&
                        s.getValue(DoorBlock.HINGE)==(side==0?DoorHingeSide.LEFT:DoorHingeSide.RIGHT) &&
                        s.setValue(DoorBlock.HALF,DoubleBlockHalf.UPPER)==upper &&
                        at(parts,y-1).isSolidRender(),this);
            }
            read.increment();
        }
    }
    static void add(String type,int x,int y,int z,String block) {
        new Probe(type,x,y,z,block,-1,-1).add();
    }
    static List<String[]> rows(Path file)throws IOException {
        try(var in=Files.lines(file)){return in.skip(1).map(s->s.split("\t")).toList();}
    }
    static void door(String[] a,int start,int width) {
        int x=Integer.parseInt(a[start]),y=Integer.parseInt(a[start+1]),z=Integer.parseInt(a[start+2]);
        int facing=Integer.parseInt(a[start+3]);
        var axis=direction(facing).getClockWise();
        Check.require(width==1 || width==2,"door width "+width);
        for(int j=0;j<width;j++) {
            int u=x+j*axis.getStepX(),v=z+j*axis.getStepZ();
            new Probe("door",u,y,v,"oak_door",facing,j).add();
            doorLeaves++;
        }
    }
    static void plan(Path base)throws IOException {
        for(String[] a:rows(base.resolve("assembly.tsv"))) {
            if(a[3].equals("door"))door(a,4,2);
        }
        for(String line:Files.readAllLines(base.resolveSibling("portals.tsv"))) {
            String[] a=line.split("\t");
            door(a,3,Integer.parseInt(a[7]));
            if(a[0].equals("MinePortal"))northEntry=Integer.parseInt(a[5]);
        }
        for(String[] a:rows(base.resolve("footsteps.tsv"))) {
            Check.require(a[6].equals("0"),"Unexpected full riser on "+a[0]+" to "+a[1]);
            add("step",Integer.parseInt(a[3]),Integer.parseInt(a[4])-1,Integer.parseInt(a[5]),a[7]);
            steps++;
        }
        for(String[] a:rows(base.resolve("north.tsv"))) {
            int x=Integer.parseInt(a[2]),y=Integer.parseInt(a[3]),z=Integer.parseInt(a[4]);
            switch(a[0]) {
                case "arch_north","arch_south" -> {
                    for(int h=0;h<6;h++)for(int u=-2;u<2;u++)
                        if(h<5 || u==-1 || u==0)add(a[0],x+u,y+h,z,a[1]);
                }
                case "screen218","screen223" -> {
                    for(int u=-3;u<3;u++)for(int h=0;h<3;h++)add(a[0],x,y+h,z+u,a[1]);
                }
                case "backing","core","cap" -> {
                    if(a[0].equals("core")) {
                        gold++;
                        mostSoutherlyGold=Math.max(mostSoutherlyGold,z);
                    }
                    add(a[0],x,y,z,a[1]);
                }
                default -> throw new IOException(a[0]);
            }
        }
        Check.require(northEntry!=Integer.MIN_VALUE && northEntry< -2820 &&
           mostSoutherlyGold<northEntry-15 && gold>0,"North forecourt orientation failed");
    }
    static void finish() {
        int count=requested.values().stream().mapToInt(List::size).sum();
        Check.require(steps>0 && doorLeaves>0 && count==read.sum(),read+" of "+count);
        Check.require(Check.counts[BuiltInRegistries.BLOCK.getId(Blocks.GOLD_BLOCK)].sum()==gold,
                "Unexpected gold outside the sculpture");
        System.out.printf("Confirmed %d location checks including %d steps and %d open leaves; "+
                "all %d solid gold blocks north of entrance z=%d.%n",count,steps,doorLeaves,gold,northEntry);
    }
}
