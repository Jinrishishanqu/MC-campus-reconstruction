import com.mojang.serialization.Dynamic;
import com.mojang.serialization.Lifecycle;
import net.minecraft.SharedConstants;
import net.minecraft.commands.Commands;
import net.minecraft.commands.functions.CommandFunction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.resources.*;
import net.minecraft.server.*;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.level.chunk.storage.SerializableChunkData;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.levelgen.*;
import net.minecraft.world.level.storage.*;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.zip.InflaterInputStream;

/** Open the world read-only. Optional audit tables go outside the save. */
public class Check {
    static final LevelHeightAccessor height=LevelHeightAccessor.create(-64,384);
    static final LongAdder chunks=new LongAdder();
    static final LongAdder[] counts=new LongAdder[65536];
    static final ConcurrentMap<BlockState,LongAdder> decoded=new ConcurrentHashMap<>();
    static final Set<String> verified=ConcurrentHashMap.newKeySet();
    static final Map<Long,List<Landing>> landings=new HashMap<>();
    static PalettedContainerFactory factory;
    static PassageAudit audit;
    static long key(int x,int z) {return ((long)x<<32)|(z&0xffffffffL);}
    static void require(boolean ok,Object reason) {
        if(!ok) throw new IllegalStateException(reason.toString());
    }
    record Landing(String name,int x,int y,int z) {
        void register() {
            landings.computeIfAbsent(key(x>>4,z>>4),k->new ArrayList<>()).add(this);
        }
        void check(LevelChunkSection[] a) {
            int top=-65;
            for(int h=319;h>=-64;h--) {
                var b=a[(h+64)>>4].getBlockState(x&15,h&15,z&15);
                if (!b.isAir()) top=Math.max(top,h);
                if (h==y-1) require(b.isSolidRender() && b.getFluidState().isEmpty(),name+" floor "+b);
                if (h==y || h==y+1) require(b.isAir(),name+" headspace "+b);
            }
            if(name.equals("spawn")) require(top==y-1,"Spawn obstructed, top="+top);
            verified.add(name);
        }
    }
    static CompoundTag data(Path path,String k) throws IOException {
        var raw=NbtIo.readCompressed(path,NbtAccounter.unlimitedHeap());
        return raw.getCompound(k).orElseThrow();
    }
    static void initialise(Path world) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var level=new Dynamic<>(NbtOps.INSTANCE,data(world.resolve("level.dat"),"Data"));
        var cfg=LevelStorageSource.readDataConfig(level);
        var packs=ServerPacksSource.createPackRepository(world.resolve("datapacks"),
                new net.minecraft.world.level.validation.DirectoryValidator(path->false));
        packs.reload();
        packs.setSelected(cfg.dataPacks().getEnabled());
        require(packs.getSelectedIds().contains("file/csu") &&
                packs.getPack("file/csu").getCompatibility().isCompatible(),packs.getSelectedIds());
        var layers=RegistryLayer.createRegistryAccess();
        try(var rm=new MultiPackResourceManager(PackType.SERVER_DATA,packs.openAllSelected())) {
            var base=layers.getAccessForLoading(RegistryLayer.WORLD);
            for (var pending:net.minecraft.tags.TagLoader.loadTagsForExistingRegistries(rm,base)) pending.apply();
            var w=RegistryDataLoader.load(rm,base.listRegistries().toList(),
                        RegistryDataLoader.WORLD_REGISTRIES,Runnable::run).join();
            layers=layers.replaceFrom(RegistryLayer.WORLD,w);
        }
        var access=layers.compositeAccess();
        factory=PalettedContainerFactory.create(access);
        var ops=access.createSerializationContext(NbtOps.INSTANCE);
        var settings=LevelSettings.parse(level,cfg);
        var meta=PrimaryLevelData.parse(level,settings,PrimaryLevelData.SpecialWorldProperty.FLAT,Lifecycle.stable());
        var pos=meta.getRespawnData().pos();
        new Landing("spawn",pos.getX(),pos.getY(),pos.getZ()).register();
        require(meta.getGameType()==GameType.CREATIVE && settings.allowCommands(),settings);
        System.out.println(meta.getLevelName()+" "+meta.getGameType()+" "+meta.getDifficulty()+" "+pos);
        Path saved=world.resolve("data/minecraft");
        var gen=WorldGenSettings.CODEC.parse(ops,data(saved.resolve("world_gen_settings.dat"),"data")).getOrThrow();
        var flat=(FlatLevelSource)gen.dimensions().overworld();
        require(!gen.options().generateStructures() && flat.settings().getLayers().stream()
                .allMatch(b->b==null || b.isAir()),gen);
        var biome=flat.settings().getBiome().value();
        var expected=com.google.gson.JsonParser.parseString(Files.readString(
            world.resolve("datapacks/csu/data/minecraft/worldgen/biome/the_void.json")))
            .getAsJsonObject().getAsJsonObject("effects");
        Map<String,Integer> actual=Map.of("grass_color",biome.getGrassColor(0,0),
            "foliage_color",biome.getFoliageColor(),"water_color",biome.getWaterColor());
        actual.forEach((key,value)->require((value&0xffffff)==Integer.decode(expected.get(key).getAsString()),key));
        System.out.println("Checked void biome tints "+actual);
        var rules=GameRules.codec(cfg.enabledFeatures()).parse(ops,data(saved.resolve("game_rules.dat"),"data")).getOrThrow();
        require(rules.get(GameRules.RESPAWN_RADIUS)==0 && !rules.get(GameRules.ADVANCE_TIME)
                    && !rules.get(GameRules.SPAWN_MOBS),rules);
        var commands=new Commands(Commands.CommandSelection.ALL,Commands.createValidationContext(access));
        var source=Commands.createCompilationContext(PermissionSet.ALL_PERMISSIONS);
        try(var files=Files.list(world.resolve("datapacks/csu/data/csu/function"))) {
            for(Path p:files.toList()) {
                var name=p.getFileName().toString().replace(".mcfunction","");
                var lines=Files.readAllLines(p);
                CommandFunction.fromLines(Identifier.parse("csu:"+name),commands.getDispatcher(),source,lines);
                var fields=lines.getFirst().split(" ");
                int x=(int)Math.floor(Double.parseDouble(fields[6])), z=(int)Math.floor(Double.parseDouble(fields[8]));
                new Landing(name,x,Integer.parseInt(fields[7]),z).register();
            }
        }
        System.out.println("Void generator, rules and functions parsed");
    }
    static int bits(long[] packed,int i) {
        return (int)(packed[i/7]>>>(9*(i%7)))&511;
    }
    static void readRegion(Path path,boolean sample) throws IOException {
        String[] name=path.getFileName().toString().split("\\.");
        int rx=Integer.parseInt(name[1]),rz=Integer.parseInt(name[2]);
        var buf=Files.readAllBytes(path);
        ByteBuffer index=ByteBuffer.wrap(buf);
        BitSet used=new BitSet(); used.set(0,2);
        boolean first=true;
        long[] histogram=new long[counts.length];
        var stateIds=new IdentityHashMap<BlockState,Integer>();
        var exact=new IdentityHashMap<BlockState,long[]>();
        int[] tops=new int[256],floors=new int[256],bare=new int[256];
        for (int i=0;i<1024;i++) {
            int loc=index.getInt(i*4);
            if(loc==0) continue;
            int x=rx*32+(i&31), z=rz*32+(i>>5);
            int sector=loc>>>8, n=loc&255,offset=sector*4096;
            int len=index.getInt(offset);
            require(len>1 && len+4<=n*4096 && buf[offset+4]==2,path);
            require(used.get(sector,sector+n).isEmpty(),path);
            used.set(sector,sector+n);
            var targets=landings.get(key(x,z));
            if(sample && targets==null && !first) continue;
            first=false;
            CompoundTag tag;
            try(var in=new DataInputStream(new InflaterInputStream(new ByteArrayInputStream(buf,offset+5,len-1)))) {
                tag=NbtIo.read(in);
                require(in.read()==-1,path);
            }
            var chunk=SerializableChunkData.parse(height,factory,tag);
            require(chunk!=null && chunk.chunkPos().equals(new ChunkPos(x,z)) && chunk.minSectionY()==-4,path);
            require(chunk.sectionData().size()==24 && tag.getIntOr("DataVersion",0)==5023,path);
            var parts=new LevelChunkSection[24];
            Arrays.fill(tops,0);Arrays.fill(floors,0);Arrays.fill(bare,0);
            for(var s:chunk.sectionData()) {
                var section=s.chunkSection();
                parts[s.y()+4]=section;
                if(section.hasOnlyAir()) continue;
                for(int j=0;j<4096;j++) {
                    var state=section.getBlockState(j&15,j>>8,(j>>4)&15);
                    if(state.isAir()) continue;
                    exact.computeIfAbsent(state,k->new long[1])[0]++;
                    Integer id=stateIds.get(state);
                    if(id==null) {
                        id=BuiltInRegistries.BLOCK.getId(state.getBlock());
                        stateIds.put(state,id);
                        if(state.getBlock() instanceof net.minecraft.world.level.block.SlabBlock)
                            require(state.getValue(net.minecraft.world.level.block.SlabBlock.TYPE)==
                                net.minecraft.world.level.block.state.properties.SlabType.BOTTOM,state);
                        if(state.getBlock() instanceof LeavesBlock) require(state.getValue(LeavesBlock.PERSISTENT),state);
                    }
                    histogram[id]++;
                    int col=j&255,y=(s.y()+4)*16+(j>>8)+1;
                    tops[col]=y;
                    if (!state.is(Blocks.WATER)) floors[col]=y;
                    if (!(state.getBlock() instanceof LeavesBlock)) bare[col]=y;
                }
            }
            for(var entry:chunk.heightmaps().entrySet()) {
                int[] expected=switch(entry.getKey()) {
                    case OCEAN_FLOOR -> floors;
                    case MOTION_BLOCKING_NO_LEAVES -> bare;
                    default -> tops;
                };
                for(int col=0;col<256;col++)
                    if(bits(entry.getValue(),col)!=expected[col]) throw new IOException(path+" "+x+","+z+" "+entry.getKey()+" col "+col);
            }
            require(chunk.heightmaps().size()==4,path);
            if (targets!=null) for(var t:targets)t.check(parts);
            var probes=Stored.requested.get(key(x,z));
            if(probes!=null)for(var p:probes)p.check(parts);
            if(audit!=null)audit.capture(x,z,parts);
            chunks.increment();
        }
        require(used.cardinality()*4096==buf.length,path);
        exact.forEach((s,n)->decoded.computeIfAbsent(s,k->new LongAdder()).add(n[0]));
        for(int k=0;k<histogram.length;k++) if(histogram[k]!=0)counts[k].add(histogram[k]);
    }
    public static void main(String[] args) throws Exception {
        require(args.length==1 || (args.length==2 && Set.of("--audit","sample","--sample").contains(args[1])),
                "Usage: Check result [--audit | --sample]");
        Path base=Path.of(args[0]),world=base.resolve("world");
        boolean report=args.length>1 && args[1].equals("--audit");
        boolean sample=args.length>1 && !report;
        for(int k=0;k<counts.length;k++) counts[k]=new LongAdder();
        initialise(world);
        if(!sample)Stored.plan(base);
        if(report)audit=new PassageAudit(base);
        try(var files=Files.list(world.resolve("dimensions/minecraft/overworld/region"));
            var queue=Executors.newFixedThreadPool(5)) {
            List<Future<?>> jobs=new ArrayList<>();
            for(Path p:files.toList())
                jobs.add(queue.submit(()->{readRegion(p,sample);return null;}));
            for(var f:jobs)f.get();
        }
        require(verified.size()==landings.values().stream().mapToInt(List::size).sum(),verified);
        var lines=Files.readAllLines(base.resolve("blocks.tsv"));
        if(!sample) {
            Stored.finish();
            Path stateTable=base.resolve("states.tsv");
            if(Files.exists(stateTable)) {
                var expected=new TreeMap<String,Long>();
                for(String line:Files.readAllLines(stateTable)) {
                    String[] pair=line.split("\t");
                    expected.put(pair[0],Long.parseLong(pair[1]));
                }
                decoded.forEach((s,n)->require(Objects.equals(expected.remove(s.toString()),n.sum()),s+" decoded "+n));
                require(expected.isEmpty(),expected);
                System.out.println("Verified "+decoded.size()+" distinct block states and exact counts.");
            }
            require(chunks.sum()==Long.parseLong(lines.getFirst().split(" ")[0]),chunks);
            for(String row:lines.subList(1,lines.size())) {
                String[] p=row.split("\t");
                var block=BuiltInRegistries.BLOCK.getValue(Identifier.withDefaultNamespace(p[0]));
                int idx=BuiltInRegistries.BLOCK.getId(block);
                require(block!=Blocks.AIR && counts[idx].sum()==Long.parseLong(p[1]),row+" decoded "+counts[idx]);
            }
        }
        if(audit!=null)audit.finish(base);
        System.out.println("Verified "+chunks+" native chunks and "+verified.size()+" landings.");
    }
}
