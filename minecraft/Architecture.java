import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.resources.Identifier;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import static net.minecraft.world.level.block.StairBlock.*;

/** Apply model-driven GDPC assemblies after the terrain and building shells meet.
 * The first 256 entries are implicit material defaults. Only sections with
 * non-default block states need a second array. */
final class Architecture extends Campus {
    static final BlockState[] states=new BlockState[65536];
    static final int[] material=new int[states.length];
    static final Tag[] tags=new Tag[states.length];
    static final IdentityHashMap<BlockState,Integer> ids=new IdentityHashMap<>();
    static int size=256;
    static final int[] NX={0,-1,0,1}, NZ={1,0,-1,0};
    static final Map<String,Integer> stats=new TreeMap<>();

    static boolean support(int b) {
        String name=blocks.get(b);
        return b!=POST && !name.endsWith("_slab") && !name.endsWith("_leaves")
            && !name.endsWith("_pane") && !name.endsWith("_door") && !name.endsWith("_stairs")
            && !name.endsWith("_trapdoor");
    }
    static void stat(String k) { stats.merge(k,1,Integer::sum); }
    static BlockState base(int i) {
        if(states[i]==null) {
            var b=BuiltInRegistries.BLOCK.getOptional(Identifier.withDefaultNamespace(blocks.get(i))).orElseThrow();
            BlockState s=b.defaultBlockState();
            if (b instanceof LeavesBlock) s=s.setValue(LeavesBlock.PERSISTENT,true);
            states[i]=s; material[i]=i;
            ids.put(s,i);
        }
        return states[i];
    }
    static int code(BlockState s) {
        Integer known=ids.get(s);
        if(known!=null) return known;
        int b=id(BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath());
        if(base(b)==s) return b;
        if(size==states.length) throw new IllegalStateException("State overflow");
        ids.put(s,size); material[size]=b; states[size]=s;
        return size++;
    }
    static <T extends Comparable<T>> BlockState with(BlockState s, Property<T> prop, String value) {
        return s.setValue(prop,prop.getValue(value).orElseThrow());
    }
    static int spec(String name,String data) {
        BlockState s=base(id(name));
        if (!data.isEmpty()) for(String item:data.split(",")) {
            String[] kv=item.split("=");
            s=with(s, Objects.requireNonNull(s.getBlock().getStateDefinition().getProperty(kv[0]),name),kv[1]);
        }
        return code(s);
    }
    static int exact(int x,int y,int z) {
        Chunk c=at(x,z);
        if(c==null || y< -64 || y>319)return 0;
        int col=column(x,z);
        int k=c.state((y+64)>>4,((y&15)<<8)+col);
        return k==0 ? c.get(col,y)&255 : k;
    }
    static BlockState state(int x,int y,int z) { return base(exact(x,y,z)); }
    static void put(int x,int y,int z,int k,int rank) {
        Chunk c=ensure(x,z);
        int sy=(y+64)>>4,idx=((y&15)<<8)+column(x,z);
        if(c.sections[sy]==null) c.sections[sy]=new char[4096];
        // A cleared entrance still owns its two-cell high air corridor.
        c.sections[sy][idx]=(char)((rank<<8)|material[k]);
        if (k>=256) {
            if(c.states==null) c.states=new char[24][];
            if(c.states[sy]==null)c.states[sy]=new char[4096];
        }
        if(c.states!=null && c.states[sy]!=null)c.states[sy][idx]=(char)(k>=256?k:0);
    }

    record Run(String op,int x,int y,int z,int a,int b,int c,int key) {
        Run(DataInputStream in) throws IOException {
            this(in.readUTF(),in.readInt(),in.readInt(),in.readInt(),in.readInt(),
                 in.readInt(),in.readInt(),spec(in.readUTF(),in.readUTF()));
        }
    }
    record PartSet(String family,int facing,Run[] parts) {}
    record Placement(PartSet plan,int x,int y,int z,int level,String owner) {
        void exposure(BufferedWriter log)throws IOException {
            int touched=0,total=0;
            for(var run:plan.parts)if(run.op.equals("pane"))
                for(int h=y+run.y;h<=y+run.b;h++) {
                    int u=x+run.x+NX[plan.facing],v=z+run.z+NZ[plan.facing];
                    int b=get(u,h,v);
                    if(b==DIRT || blocks.get(b).equals("grass_block"))touched++;
                    total++;
                }
            if(touched>0) {
                boolean review=touched*2>=total;
                stat(review?"window_soil_half":"window_soil_partial");
                log.write(owner+"\t"+level+"\t"+plan.family+"\t"+x+"\t"+y+"\t"+z+"\t"+plan.facing+
                        "\t"+touched+"\t"+total+"\t"+(review?"inspect":"edge")+"\n");
            }
        }
        boolean connected() {
            Set<BlockPos> slice=new HashSet<>();
            for (var run:plan.parts) if (run.op.equals("pane")) {
                var p=new BlockPos(x+run.x,y+(run.y+run.b)/2,z+run.z);
                if(!blocks.get(get(p.getX(),p.getY(),p.getZ())).endsWith("_pane"))return false;
                slice.add(p);
            }
            if(slice.isEmpty())return false;
            var queue=new ArrayDeque<BlockPos>();
            queue.add(slice.iterator().next());
            while(!queue.isEmpty()) {
                var p=queue.remove();
                if(!slice.remove(p))continue;
                var s=state(p.getX(),p.getY(),p.getZ());
                for(var d:Direction.Plane.HORIZONTAL)
                    if(s.getValue(CrossCollisionBlock.PROPERTY_BY_DIRECTION.get(d)))queue.add(p.relative(d));
            }
            return slice.isEmpty();
        }
        boolean clear() {
            // Sweep a 0.6 by 1.8 player along the centers of both open leaves.
            var empty=EmptyBlockGetter.INSTANCE;
            int a=NX[plan.facing],b=NZ[plan.facing];
            int width=(int)Arrays.stream(plan.parts).filter(r->r.op.equals("door") && r.y==0).count();
            if(width<1 || width>2 || (plan.family.equals("door") && width!=2))return false;
            for(int side=0;side<width;side++)for(int depth=-1;depth<=1;depth++) {
                int u=x+side*b+a*depth,v=z-side*a+b*depth;
                if(!state(u,y-1,v).isSolidRender())return false;
                for(int h=0;h<2;h++){
                    var s=state(u,y+h,v);
                    if(depth==0 && (!(s.getBlock() instanceof DoorBlock) || !s.getValue(DoorBlock.OPEN)))
                        return false;
                    var player=new net.minecraft.world.phys.AABB(a==0?.2:0,0,b==0?.2:0,
                            a==0?.8:1,h==0?1:.8,b==0?.8:1);
                    for(var box:s.getCollisionShape(empty,BlockPos.ZERO).toAabbs())
                        if(box.intersects(player))return false;
                }
            }
            return true;
        }
    }
    static final List<Placement> checks=new ArrayList<>();
    static void verify(Path out) throws IOException {
        try(var log=Files.newBufferedWriter(out.resolve("windows.tsv"))) {
            log.write("owner\tfloor\tfamily\tx\ty\tz\trotation\tsoil_cells\tpane_cells\tstatus\n");
            for(var p:checks)if(Details.window(p.plan.family))p.exposure(log);
        }
        for(var p:checks) {
            boolean door=p.plan.family.equals("door") || p.plan.family.equals("passage");
            boolean ok=door?p.clear():p.connected();
            stat(p.plan.family+(ok?"_checked":"_review"));
            if(door && !ok) {
                System.err.println("Blocked threshold "+p.x+","+p.y+","+p.z);
                for(int side=0;side<=1;side++)for(int depth=-1;depth<=1;depth++) {
                    int a=NX[p.plan.facing],b=NZ[p.plan.facing];
                    int x=p.x+side*b+a*depth,z=p.z-side*a+b*depth;
                    System.err.println(side+" "+depth+" "+state(x,p.y-1,z)+" "+state(x,p.y,z)+" "+state(x,p.y+1,z));
                }
            }
            if(p.plan.family.equals("mineframe") && (p.level==3||p.level==4))
                stat(ok?"mine_upper_connected":"mine_upper_review");
        }
        try(var f=Files.newBufferedWriter(out.resolve("details.tsv"))) {
            for(var row:stats.entrySet())f.write(row.getKey()+"\t"+row.getValue()+"\n");
            f.write("displays\t"+Trim.bars.size()+"\n");
        }
        if(stats.keySet().stream().anyMatch(k -> k.endsWith("_review")))
            throw new IOException("Door clearance or window connectivity failed: "+stats);
    }
    static Furniture assemble(Path input,Path out) throws IOException {
        try(var in=new DataInputStream(new BufferedInputStream(Files.newInputStream(input)));
            var log=Files.newBufferedWriter(out.resolve("assembly.tsv"))) {
            if(in.readInt()!=1)throw new IOException("Unknown fittings format");
            PartSet[] sets=new PartSet[in.readInt()];
            for (int i=0;i<sets.length;i++) {
                String family=in.readUTF();
                int r=in.readInt();
                Run[] parts=new Run[in.readInt()];
                for(int j=0;j<parts.length;j++)parts[j]=new Run(in);
                sets[i]=new PartSet(family,r,parts);
            }
            int count=in.readInt();
            var furniture=new Furniture();
            log.write("site\towner\tlevel\tfamily\tx\ty\tz\trotation\ttemplate\tplaced\n");
            for(int i=0;i<count;i++) {
                int index=in.readInt(),x=in.readInt(),y=in.readInt(),z=in.readInt(),level=in.readInt();
                String campus=in.readUTF(),owner=in.readUTF();
                var plan=sets[index];
                if(plan.family.equals("desk") || plan.family.equals("chair")) {
                    var p=new Placement(plan,x,y,z,level,owner);
                    furniture.items.add(new Furniture.Item(p,campus,index));
                    continue;
                }
                if(plan.family.equals("door") || plan.family.equals("passage") || Details.window(plan.family))
                    checks.add(new Placement(plan,x,y,z,level,owner));
                int made=0;
                for (var run:plan.parts)
                    for (int u=run.x;u<=run.a;u++) for(int h=run.y;h<=run.b;h++) for(int v=run.z;v<=run.c;v++)
                        if (place(plan,run,x+u,y+h,z+v)) made++;
                if(Set.of("chalk","screen","chart").contains(plan.family))
                    Trim.board(x,y,z,plan.facing,plan.family);
                if(plan.family.equals("mineframe") && owner.equals("way/218454589")) {
                    int w=0,h=0;
                    for(var run:plan.parts)if(run.op.equals("pane")) {
                        w++;
                        h=run.b-run.y+1;
                    }
                    Trim.frame(x,y,z,plan.facing,w,h,level);
                }
                log.write(campus+"\t"+owner+"\t"+level+"\t"+plan.family+"\t"+x+"\t"+y+"\t"+z+"\t"+plan.facing+"\t"+index+"\t"+made+"\n");
                stat(plan.family+(made==0 ? "_skipped" : "_placed"));
            }
            if(in.read()!=-1)throw new IOException("Trailing blueprint data");
            furniture.install(out,log);
            return furniture;
        }
    }
    static boolean place(PartSet plan, Run run,int x,int y,int z) {
        int old=get(x,y,z);
        if(old==WATER || blocks.get(old).endsWith("_door"))return false;
        int dx=NX[plan.facing],dz=NZ[plan.facing];
        boolean entry=plan.family.equals("door") || plan.family.equals("passage") ||
                      plan.family.equals("return_stair");
        int rank=entry ? 210 : switch(run.op) {
            case "pane" -> 200;
            case "dais" -> 111;
            case "lip" -> 170;
            default -> 190;
        };
        if(!entry && grade(x,y,z)>=rank && !(run.op.equals("board") && grade(x,y,z)==rank))return false;
        switch(run.op) {
            case "dais","board" -> {}
            case "guard" -> {
                if(old!=0 && !blocks.get(old).equals("iron_bars"))return false;
            }
            case "back" -> {
                if(old!=0 || !(state(x,y-1,z).getBlock() instanceof StairBlock))return false;
            }
            case "desktop" -> {
                if (old!=0 || get(x,y-2,z)==0) return false;
            }
            case "leg" -> {
                if (old!=0 || !blocks.get(get(x,y+1,z)).endsWith("_slab") || get(x,y-1,z)==0) return false;
            }
            case "chair" -> {
                if (old!=0 || get(x,y-1,z)==0 || get(x,y+1,z)!=0) return false;
            }
            case "lip" -> {
                if(old!=0 || get(x-dx,y,z-dz)==0)return false;
            }
            case "jamb" -> {
                if (!entry && old!=0 && (blocks.get(old).endsWith("_pane") || base(old).isSolidRender())) return false;
            }
            case "pane" -> {
                // Remove only the old sampled wall skin in front of the new opening.
                // Preserve curtains, internal partitions and all other assemblies.
                if(!entry)for (int sign:new int[]{-1,1}) {
                    int u=x+sign*dx,v=z+sign*dz;
                    var c=at(u,v);
                    if(c==null) continue;
                    int score=c.get(column(u,v),y)>>8;
                    if(score>=122 && score<=131 && get(u,y,v)!=WATER) put(u,y,v,0,0);
                }
            }
            case "tread" -> {
                if(get(x,y+1,z)!=0 || get(x,y-1,z)==0) return false;
            }
            case "clear","floor","sill","head","door" -> {}
            default -> throw new IllegalArgumentException(run.op);
        }
        put(x,y,z,run.key,rank);
        return true;
    }

    // Replace exposed one-block risers only when the adjacent surface belongs
    // to the same flight or roof. Keep the ridge and the flat landing intact.
    static int grade(int x,int y,int z) {
        Chunk c=at(x,z);
        return c==null ? 0 : c.get(column(x,z),y)>>8;
    }
    static void slope(int x,int y,int z,int rank,int b) {
        if(get(x,y+1,z)!=0) return;
        String stair=switch(blocks.get(b)) {
            case "stone_bricks" -> "stone_brick_stairs";
            case "smooth_stone" -> "stone_stairs";
            case "pale_oak_planks" -> "pale_oak_stairs";
            case "jungle_planks" -> "jungle_stairs";
            case "oak_planks" -> "oak_stairs";
            case "clay" -> "polished_diorite_stairs";
            case "bone_block","smooth_quartz","quartz_bricks" -> "smooth_quartz_stairs";
            case "polished_diorite" -> "polished_diorite_stairs";
            case "polished_tuff" -> "polished_tuff_stairs";
            case "polished_andesite" -> "polished_andesite_stairs";
            case "bricks" -> "brick_stairs";
            case "deepslate_tiles" -> "deepslate_tile_stairs";
            case "dark_prismarine" -> "dark_prismarine_stairs";
            default -> "";
        };
        if(stair.isEmpty())return;
        for(var d:Direction.Plane.HORIZONTAL) {
            int a=d.getStepX(),c=d.getStepZ();
            if(get(x-a,y,z-c)!=0)continue;
            int ledge=grade(x-a,y-1,z-c);
            if(ledge!=rank && !(rank==112 && ledge==110 && switch(blocks.get(get(x-a,y-1,z-c))) {
                case "white_concrete","white_terracotta","pale_oak_planks","polished_diorite",
                     "bone_block","smooth_stone","polished_andesite","andesite","smooth_quartz" -> true;
                default -> false;
            }))continue;
            if(grade(x+a,y,z+c)!=rank && grade(x+a,y+1,z+c)!=rank)continue;
            var s=base(id(stair)).setValue(FACING,d);
            put(x,y,z,code(s),rank);
            stat(rank==112?"flight_steps":rank==113?"exterior_steps":"roof_steps");
            return;
        }
    }
    static void surfaces() {
        for(var c:chunks)for(int s=0;s<24;s++) {
            var layer=c.sections[s];
            if(layer==null)continue;
            for(int j=0;j<4096;j++) {
                int rank=layer[j]>>8;
                if(rank>=112 && rank<=114) slope(16*c.x+(j&15),16*s-64+(j>>8),16*c.z+((j>>4)&15),rank,layer[j]&255);
            }
        }
    }

    // Thin flat bands of custom curtain wall only when anchored at BOTH ends.
    static void glazing(int x,int y,int z,int b) {
        String key=blocks.get(b);
        if(!(key.equals("glass")||key.equals("gray_stained_glass")||key.equals("light_gray_stained_glass")))return;
        if(get(x,y+1,z)!=b && get(x,y-1,z)!=b)return;
        for(int d=0;d<2;d++) {
            int dx=d,dz=1-d;
            if(!base(get(x-dx,y,z-dz)).isSolidRender())continue;
            int n=0;
            while(n<48 && get(x+n*dx,y,z+n*dz)==b && grade(x+n*dx,y,z+n*dz)==145) {
                int u=x+n*dx, v=z+n*dz;
                if(get(u+dz,y,v-dx)!=0 || get(u-dz,y,v+dx)!=0) break;
                n++;
            }
            if(n<2 || !base(get(x+n*dx,y,z+n*dz)).isSolidRender())continue;
            int pane=id(key+"_pane");
            base(pane);
            for(int j=0;j<n;j++)put(x+j*dx,y,z+j*dz,pane,191);
            stat("glazed_runs");
            return;
        }
    }
    static boolean same(BlockState b,BlockState other) {
        return other.getBlock() instanceof StairBlock && other.getValue(HALF)==b.getValue(HALF)
            && other.getValue(FACING)==b.getValue(FACING);
    }
    static BlockState neighbor(int x,int y,int z,Direction d) {
        return state(x+d.getStepX(),y,z+d.getStepZ());
    }
    static StairsShape shape(int x,int y,int z,BlockState s) {
        var f=s.getValue(FACING);
        for(int i=0;i<2;i++) {
            var other=neighbor(x,y,z,i==0?f:f.getOpposite());
            if(!(other.getBlock() instanceof StairBlock) || other.getValue(HALF)!=s.getValue(HALF)) continue;
            var side=other.getValue(FACING);
            if(side.getAxis()==f.getAxis() || same(s,neighbor(x,y,z,i==0?side.getOpposite():side)))continue;
            boolean left=side==f.getCounterClockWise();
            if(i==0)return left ? StairsShape.OUTER_LEFT : StairsShape.OUTER_RIGHT;
            return left ? StairsShape.INNER_LEFT : StairsShape.INNER_RIGHT;
        }
        return StairsShape.STRAIGHT;
    }
    static void join(int x,int y,int z,int rank) {
        BlockState s=state(x,y,z), next=s;
        if(s.getBlock() instanceof IronBarsBlock pane) {
            int arms=0;
            for(var d:Direction.Plane.HORIZONTAL) {
                var other=neighbor(x,y,z,d);
                boolean connect=pane.attachsTo(other,other.isFaceSturdy(EmptyBlockGetter.INSTANCE,BlockPos.ZERO,d.getOpposite()));
                if (connect) arms++;
                next=next.setValue(CrossCollisionBlock.PROPERTY_BY_DIRECTION.get(d),connect);
            }
            if (arms==0 && s.getBlock()!=Blocks.IRON_BARS)
                throw new IllegalStateException("Unattached pane "+x+","+y+","+z);
        } else if(s.getBlock() instanceof StairBlock) {
            next=s.setValue(SHAPE,shape(x,y,z,s));
        } else if(s.getBlock() instanceof DoorBlock) {
            boolean lower=s.getValue(DoorBlock.HALF)==DoubleBlockHalf.LOWER;
            var other=state(x,y+(lower?1:-1),z);
            if(other.getBlock()!=s.getBlock() || other.setValue(DoorBlock.HALF,s.getValue(DoorBlock.HALF))!=s ||
                other==s || (lower && !state(x,y-1,z).isSolidRender()))
                throw new IllegalStateException("Broken door at "+x+","+y+","+z);
        }
        if(next!=s)put(x,y,z,code(next),rank);
    }

    static void apply(Path source, Path out) throws IOException {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var packs=ServerPacksSource.createPackRepository(Files.createDirectory(out.resolve("registry")),
                new net.minecraft.world.level.validation.DirectoryValidator(p -> false));
        packs.reload();
        packs.setSelected(List.of("vanilla"));
        try(var rm=new MultiPackResourceManager(PackType.SERVER_DATA,packs.openAllSelected())) {
            for(var pending:TagLoader.loadTagsForExistingRegistries(rm,net.minecraft.core.RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)))pending.apply();
        }
        for(int i=0;i<blocks.size();i++)base(i);
        var furniture=assemble(source.resolve("fittings.bin"),out);
        Teaching.bridges(source);
        Teaching.guards(source);
        Trim.desks();
        Landmarks.apply(source,out);
        surfaces();
        Paving.gradeBreaks();
        for(var c:chunks)for(int s=0;s<24;s++) {
            var layer=c.sections[s];
            if(layer==null)continue;
            for(int j=0;j<4096;j++) if(layer[j]>>8==145)
                glazing(16*c.x+(j&15),16*s-64+(j>>8),16*c.z+((j>>4)&15),layer[j]&255);
        }
        boolean[] linked=new boolean[256];
        for(int b=0;b<blocks.size();b++){
            var block=base(b).getBlock();
            linked[b]=block instanceof IronBarsBlock || block instanceof StairBlock || block instanceof DoorBlock;
        }
        for(var c:chunks)for(int s=0;s<24;s++) {
            var layer=c.sections[s];
            if(layer==null)continue;
            for(int j=0;j<4096;j++)if(linked[layer[j]&255])
                join(16*c.x+(j&15),16*s-64+(j>>8),16*c.z+((j>>4)&15),layer[j]>>8);
        }
        Signage.install(source,out);
        for(int k=0;k<blocks.size();k++)base(k);
        for(int k=0;k<size;k++)if(states[k]!=null) {
            Tag t=BlockState.CODEC.encodeStart(NbtOps.INSTANCE,states[k]).getOrThrow();
            if(t instanceof CompoundTag)tags[k]=t;
        }
        furniture.verify();
        Landmarks.verify();
        Paving.clearance(out);
        verify(out);
        System.out.println("Assemblies "+stats+"; "+blocks.size()+" materials, "+(size-256)+" additional states.");
    }
}
