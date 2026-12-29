import com.mojang.math.Transformation;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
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
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;
import net.minecraft.world.level.storage.LevelStorageSource;
import net.minecraft.world.level.validation.DirectoryValidator;
import org.joml.Vector3f;
import static net.minecraft.world.level.block.state.properties.BlockStateProperties.*;

/** Four isolated window bays. Positive Z is the facade front. Java 26.3 only. */
public final class WindowStudy {
    static final int GAP = 9, WIDTH = 3*GAP + 7;
    static final Map<BlockPos, BlockState> cells = new LinkedHashMap<>();

    static void check(boolean ok, Object what) {
        if (!ok) throw new IllegalStateException(what.toString());
    }

    static BlockState state(String name) {
        return BuiltInRegistries.BLOCK.getOptional(Identifier.parse("minecraft:"+name))
                .orElseThrow().defaultBlockState();
    }

    static ListTag ints(int... xyz) {
        var list = new ListTag();
        for (int x : xyz) list.add(IntTag.valueOf(x));
        return list;
    }

    static ListTag coords(double... xyz) {
        var list = new ListTag();
        for (double x : xyz) list.add(DoubleTag.valueOf(x));
        return list;
    }

    static void measure() throws Exception {
        // Only the 80 instances of this mesh, at actual angles and sub-block offsets.
        Campus.readScene(Path.of("placed.bin"));
        var totals = new TreeMap<String, Integer>();
        for (var chunk : Campus.chunks)
            for (char[] section : chunk.sections)
                if (section != null) for (char cell : section)
                    if ((cell & 255) != 0) totals.merge(Campus.blocks.get(cell & 255), 1, Integer::sum);
        System.out.println("Original poses, window parts only: " + totals);
        checkCuts();
        // The normalized test cell is far from these world positions.
        check(Campus.at(0,0) == null && Campus.at(0,-1) == null, "Probe area in use");
        Campus.readScene(Path.of("sample.bin"));
    }

    // A diagonal touch between full cubes doesn't create an arm between two panes.
    // Inspect each mid-height cut in isolation, without inventing wall attachments.
    static void checkCuts() throws Exception {
        int glass = Campus.id("glass"), disconnected = 0;
        Map<Integer,Integer> sizes = new TreeMap<>();
        var used = new HashSet<BlockPos>();
        for (String line : Files.readAllLines(Path.of("centers.txt"))) {
            double[] c = Arrays.stream(line.split(" ")).mapToDouble(Double::parseDouble).toArray();
            var mid = BlockPos.containing(c[0]*Campus.SCALE, Campus.height(c[1]), c[2]*Campus.SCALE);
            var cut = new HashSet<BlockPos>();
            for (int x=-3; x<=3; x++) for (int z=-3; z<=3; z++) {
                var p = mid.offset(x,0,z);
                if (Campus.get(p.getX(),p.getY(),p.getZ()) == glass) {
                    check(used.add(p), "Overlapping cuts at "+p);
                    cut.add(p);
                }
            }
            check(!cut.isEmpty(),mid);
            sizes.merge(cut.size(),1,Integer::sum);
            var queue = new ArrayDeque<BlockPos>();
            queue.add(cut.iterator().next());
            while (!queue.isEmpty()) {
                var p = queue.remove();
                if (cut.remove(p)) for (var d : Direction.Plane.HORIZONTAL) queue.add(p.relative(d));
            }
            if (!cut.isEmpty()) disconnected++;
        }
        System.out.println("Mid-height glass counts: "+sizes+", disconnected cuts: "+disconnected);
    }

    static void build(String choice) {
        var sill = Blocks.POLISHED_DIORITE_STAIRS.defaultBlockState()
                .setValue(HORIZONTAL_FACING, Direction.NORTH).setValue(HALF, Half.TOP);
        var sample = new TreeMap<String, Integer>();
        for (int i=0; i<4; i++) {
            // Left/right neighbors are a continuous row of panes or full brick jambs.
            var pane = (i<2 ? Blocks.GLASS_PANE.defaultBlockState() : state(choice))
                    .setValue(EAST,true).setValue(WEST,true);
            for (int x=0; x<7; x++) for (int y=0; y<8; y++) {
                boolean opening = x>0 && x<6 && y>=2 && y<7;
                var pos = new BlockPos(i*GAP+x, y, 0);
                if (!opening) cells.put(pos, Blocks.BRICKS.defaultBlockState());
                if (i==0) {
                    // The original sampler runs without changing its priority or material rules.
                    int id = Campus.get(x,y,0);
                    if (id!=0) {
                        String key = Campus.blocks.get(id);
                        sample.merge(key,1,Integer::sum);
                        cells.put(pos, state(key));
                    }
                    check(Campus.get(x,y,-1)==0 && Campus.get(x,y,1)==0, "Additional depth");
                } else if (opening) cells.put(pos, pane);
                else if (x>0 && x<6 && y==1) cells.put(pos, sill);
            }
        }
        System.out.println("Aligned sample A without surround: "+sample);
    }

    static ListTag decorations() throws Exception {
        var all = new ListTag();
        for (String row : Files.readAllLines(Path.of("trim.txt"))) {
            String[] f = row.split(" ");
            double x = 3*GAP+Double.parseDouble(f[1]), y = Double.parseDouble(f[2]);
            double z = Double.parseDouble(f[3]);
            var scale = new Vector3f(Float.parseFloat(f[4]), Float.parseFloat(f[5]), Float.parseFloat(f[6]));
            check(x>=3*GAP+1 && x+scale.x<=WIDTH-1 && y>=2 && y+scale.y<=7 &&
                  z>.5625 && z+scale.z<1, row);
            var entity = new CompoundTag();
            entity.putString("id", "minecraft:block_display");
            entity.store("block_state", BlockState.CODEC, state(f[0]));
            entity.store("transformation", Transformation.EXTENDED_CODEC, new Transformation(null,null,scale,null));
            var part = new CompoundTag();
            part.put("pos", coords(x,y,z));
            part.put("blockPos", ints((int)x,(int)y,(int)z));
            part.put("nbt", entity);
            all.add(part);
        }
        return all;
    }

    static StructureTemplate load(CompoundTag root) {
        var template = new StructureTemplate();
        template.load(BuiltInRegistries.BLOCK,root);
        return template;
    }

    static void write(Path file) throws Exception {
        var ids = new LinkedHashMap<BlockState,Integer>();
        var blocks = new ListTag();
        for (var entry : cells.entrySet()) {
            var item = new CompoundTag();
            var p = entry.getKey();
            item.put("pos", ints(p.getX(),p.getY(),p.getZ()));
            item.putInt("state", ids.computeIfAbsent(entry.getValue(), k -> ids.size()));
            blocks.add(item);
        }
        var palette = new ListTag();
        for (var s : ids.keySet()) palette.add(NbtUtils.writeBlockState(s));
        var root = new CompoundTag();
        root.put("size", ints(WIDTH,8,1));
        root.put("blocks", blocks);
        root.put("palette", palette);
        root.put("entities", decorations());
        NbtIo.writeCompressed(load(root).save(new CompoundTag()),file);
    }

    static void packAndVerify(Path file) throws Exception {
        var folder = Files.createDirectory(Path.of("datapacks"));
        var pack = folder.resolve("CSU-window-study-26.3.zip");
        try (var zip = new ZipOutputStream(Files.newOutputStream(pack))) {
            zip.putNextEntry(new ZipEntry("pack.mcmeta"));
            zip.write("""
                {"pack":{"description":"CSU window study / Java 26.3","min_format":121,"max_format":121}}
                """.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            zip.putNextEntry(new ZipEntry("data/csu_lab/structure/windows.nbt"));
            Files.copy(file,zip);
        }
        var packs = ServerPacksSource.createPackRepository(folder,new DirectoryValidator(p -> false));
        packs.reload();
        var name = "file/"+pack.getFileName();
        packs.setSelected(List.of("vanilla",name));
        check(packs.getSelectedIds().contains(name) && packs.getPack(name).getCompatibility().isCompatible(),name);
        var storage = LevelStorageSource.createDefault(Path.of("scratch"));
        try (var access = storage.createAccess("probe");
             var rm = new MultiPackResourceManager(PackType.SERVER_DATA,packs.openAllSelected())) {
            var manager = new StructureTemplateManager(rm,access,DataFixers.getDataFixer(),BuiltInRegistries.BLOCK);
            verify(manager.get(Identifier.parse("csu_lab:windows")).orElseThrow());
        }
    }

    static void verify(StructureTemplate template) throws Exception {
        check(template.getSize().equals(new net.minecraft.core.Vec3i(WIDTH,8,1)), template.getSize());
        var actual = new HashMap<BlockPos,BlockState>();
        var types = new HashSet<Block>();
        for (var s : cells.values()) types.add(s.getBlock());
        for (var b : types)
            for (var item : template.filterBlocks(BlockPos.ZERO,new StructurePlaceSettings(),b))
                check(actual.put(item.pos(),item.state())==null,item.pos());
        check(actual.equals(cells), "State or position changed on round trip");
        int panes=0, stairs=0;
        var projection = new ArrayList<String>();
        var air = EmptyBlockGetter.INSTANCE;
        for (var entry : actual.entrySet()) {
            var p = entry.getKey();
            var s = entry.getValue();
            var id = BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath();
            projection.add(p.getX()+" "+p.getY()+" "+id);
            if (s.getBlock() instanceof IronBarsBlock pane) {
                panes++;
                for (var d : Direction.Plane.HORIZONTAL) {
                    var q = p.relative(d);
                    var other = actual.getOrDefault(q,Blocks.AIR.defaultBlockState());
                    boolean attaches = pane.attachsTo(other,other.isFaceSturdy(air,q,d.getOpposite()));
                    check(attaches==s.getValue(CrossCollisionBlock.PROPERTY_BY_DIRECTION.get(d)),p);
                }
            }
            if (s.getBlock() instanceof StairBlock) {
                stairs++;
                check(s.getValue(HALF)==Half.TOP && s.getValue(HORIZONTAL_FACING)==Direction.NORTH,p);
            }
        }
        check(panes==75 && stairs==15, "Pane/sill count");
        for (int i=0; i<4; i++) {
            var p = new BlockPos(GAP*i+3,4,0);
            var box = actual.get(p).getCollisionShape(air,p).bounds();
            double thickness = box.maxZ-box.minZ;
            check(thickness==(i==0 ? 1 : .125), thickness);
            System.out.printf(Locale.ROOT,"%c center %.4f blocks (%.2f mm)%n",
                    'A'+i,thickness,1000*thickness/Campus.SCALE);
        }
        var displays = template.save(new CompoundTag()).getList("entities").orElseThrow();
        check(displays.size()==8,displays.size());
        for (var item : displays) {
            var e = item.asCompound().orElseThrow().getCompound("nbt").orElseThrow();
            check(e.getStringOr("id","").equals("minecraft:block_display"), e);
            check(!BlockState.CODEC.parse(NbtOps.INSTANCE,e.get("block_state")).getOrThrow().isAir(),e);
            Transformation.EXTENDED_CODEC.parse(NbtOps.INSTANCE,e.get("transformation")).getOrThrow();
        }
        System.out.printf("Read back %d blocks, %d panes, %d sills and %d display records%n",
                actual.size(),panes,stairs,displays.size());
        Collections.sort(projection);
        Files.write(Path.of("front.txt"),projection);
    }

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        measure();
        build(args[0]);
        var file = Path.of("windows.nbt");
        write(file);
        check(NbtIo.readCompressed(file,NbtAccounter.unlimitedHeap()).getIntOr("DataVersion",0)==5023,"DataVersion");
        packAndVerify(file);
    }
}
