import java.io.*;
import java.nio.ByteBuffer;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.zip.Deflater;

/** Java 26.3 (5023) Anvil. The world directory is always created from scratch. */
final class Region {
    static final int VERSION=5023;
    static final String VOID="minecraft:the_void";
    static final LongAdder total=new LongAdder();
    static final LongAdder[] counts=new LongAdder[65536];
    static final AtomicInteger maxPalette=new AtomicInteger();
    static final AtomicInteger low=new AtomicInteger(320), high=new AtomicInteger(-64);
    static final boolean[] leaves=new boolean[256];

    static final class Nbt extends DataOutputStream {
        Nbt(OutputStream out){super(out);}
        void field(int type,String name) throws IOException { writeByte(type); writeUTF(name); }
        void start(String key) throws IOException { field(10,key); }
        void end() throws IOException { writeByte(0); }
        void str(String key,String value) throws IOException { field(8,key); writeUTF(value); }
        void integer(String key,int value) throws IOException { field(3,key); writeInt(value); }
        void list(String key,int type,int size) throws IOException {field(9,key);writeByte(type);writeInt(size);}
        void zeros(String key) throws IOException {field(4,key);writeLong(0);}
        void packed(String key,int[] data,int bits) throws IOException {
            int per=64/bits;
            field(12,key);
            writeInt((data.length+per-1)/per);
            for(int i=0;i<data.length;i+=per) {
                long word=0;
                int n=Math.min(per,data.length-i);
                for(int j=0;j<n;j++) word|=((long)data[i+j])<<(j*bits);
                writeLong(word);
            }
        }
        void biome(int y) throws IOException {
            start("biomes");
            list("palette",8,1); writeUTF(VOID);
            end();
            field(1,"Y"); writeByte(y);
        }
        void palette(int[] pal,int size,boolean mixed) throws IOException {
            // The new Codec uses strings for default states. NbtOps wraps
            // strings under the empty key when a list also has compounds.
            list("palette",mixed?10:8,size);
            for (int j=0;j<size;j++) {
                int id=pal[j];
                String key="minecraft:"+Campus.blocks.get(Architecture.material[id]);
                if (!mixed) writeUTF(key);
                else {
                    if (Architecture.tags[id]!=null) Architecture.tags[id].write(this);
                    else { str("",key); end(); }
                }
            }
        }
    }

    static class Encoder implements AutoCloseable {
        final ByteArrayOutputStream bytes=new ByteArrayOutputStream(65536);
        final Nbt n=new Nbt(bytes);
        final int[] palette=new int[4096],index=new int[65536],packed=new int[4096];
        final int[] top=new int[256],floor=new int[256],bare=new int[256];
        final long[] histogram=new long[Architecture.size];
        Encoder() {Arrays.fill(index,-1);}
        final Deflater deflater=new Deflater(5);
        final byte[] zip=new byte[512*1024];
        int minY=320,maxY=-64,biggest=0;
        int chunk(Campus.Chunk c) throws IOException {
            bytes.reset();
            Arrays.fill(top,0); Arrays.fill(floor,0); Arrays.fill(bare,0);
            n.start("");
            n.integer("DataVersion",VERSION); n.str("Status","minecraft:full");
            n.integer("xPos",c.x); n.integer("zPos",c.z); n.integer("yPos",-4);
            n.zeros("LastUpdate"); n.zeros("InhabitedTime");
            n.field(1,"isLightOn"); n.writeByte(0);
            n.list("sections",10,24);
            for(int s=0;s<24;s++) {
                char[] sec=c.sections[s];
                n.biome(s-4);
                n.start("block_states");
                if (sec==null) {
                    n.list("palette",8,1); n.writeUTF("minecraft:air");
                } else {
                    int size=0;
                    boolean mixed=false;
                    for (int j=0;j<4096;j++) {
                        int b=sec[j]&255;
                        int k=c.state(s,j);
                        if(k==0)k=b;
                        if(index[k]<0) {
                            palette[size]=k;
                            index[k]=size++;
                            mixed|=Architecture.tags[k]!=null;
                        }
                        packed[j]=index[k];
                        if(b==0) continue;
                        histogram[k]++;
                        int col=j&255,y=(s<<4)+(j>>8)+1;
                        top[col]=y;
                        if (b!=Campus.WATER) floor[col]=y;
                        if (!leaves[b]) bare[col]=y;
                        minY=Math.min(minY,y-65);
                        maxY=Math.max(maxY,y-65);
                    }
                    biggest=Math.max(biggest,size);
                    n.palette(palette,size,mixed);
                    for(int u=0;u<size;u++)index[palette[u]]=-1;
                    if (size>1) n.packed("data",packed,Math.max(4,32-Integer.numberOfLeadingZeros(size-1)));
                }
                n.end(); n.end();
            }
            n.start("Heightmaps");
            n.packed("WORLD_SURFACE",top,9); n.packed("OCEAN_FLOOR",floor,9);
            n.packed("MOTION_BLOCKING",top,9); n.packed("MOTION_BLOCKING_NO_LEAVES",bare,9);
            n.end();
            n.start("structures"); n.start("starts"); n.end(); n.start("References"); n.end(); n.end();
            n.list("PostProcessing",9,24);
            for(int s=0;s<24;s++){ n.writeByte(0); n.writeInt(0); }
            for(String k:List.of("block_entities","block_ticks","fluid_ticks")) n.list(k,0,0);
            n.end();
            deflater.reset();
            deflater.setInput(bytes.toByteArray());
            deflater.finish();
            int length=deflater.deflate(zip);
            if(!deflater.finished()) throw new IOException("Overflow");
            return length;
        }
        public void close() {
            deflater.end();
            for (int j=1;j<histogram.length;j++) {
                total.add(histogram[j]);
                counts[j].add(histogram[j]);
            }
            low.accumulateAndGet(minY,Math::min);
            high.accumulateAndGet(maxY,Math::max);
            maxPalette.accumulateAndGet(biggest,Math::max);
        }
    }

    static void region(Path dir,String name,List<Campus.Chunk> list) throws IOException {
        ByteBuffer header=ByteBuffer.allocate(8192);
        int t=(int)(System.currentTimeMillis()/1000L);
        byte[] zeros=new byte[4096];
        try (Encoder enc=new Encoder();
             var file=new RandomAccessFile(dir.resolve(name).toFile(),"rw")) {
            file.seek(8192);
            for(Campus.Chunk c:list) {
                int len=enc.chunk(c);
                int count=(5+len+4095)/4096;
                int idx=4*((c.x&31)+32*(c.z&31));
                if (header.getInt(idx)!=0 || count>=256) throw new IOException(name);
                header.putInt(idx,((int)(file.getFilePointer()/4096)<<8)|count);
                header.putInt(idx+4096,t);
                file.writeInt(len+1);
                file.writeByte(2);
                file.write(enc.zip,0,len);
                file.write(zeros,0,4096*count-len-5);
            }
            file.seek(0);
            file.write(header.array());
        }
    }
    static void write(Path out,List<Campus.Chunk> chunks) throws IOException {
        for(int i=0;i<counts.length;i++) counts[i]=new LongAdder();
        for(int i=0;i<Campus.blocks.size();i++) leaves[i]=Campus.blocks.get(i).endsWith("_leaves");
        Path dir=Files.createDirectories(out.resolve("world/dimensions/minecraft/overworld/region"));
        Map<String,List<Campus.Chunk>> regions=new TreeMap<>();
        for(Campus.Chunk c:chunks)
            regions.computeIfAbsent("r."+(c.x>>5)+"."+(c.z>>5)+".mca",k->new ArrayList<>()).add(c);
        try (var pool=Executors.newFixedThreadPool(6)) {
            var jobs=new ArrayList<Future<?>>();
            regions.forEach((k,v)->jobs.add(pool.submit(()-> { region(dir,k,v); return null; })));
            for (var job:jobs) {
                try { job.get(); }
                catch(InterruptedException|ExecutionException e){throw new IOException(e);}
            }
        }
        String stats=String.format("%d chunks, %d regions, %d non-air, Y %d..%d, max palette %d",
                chunks.size(),regions.size(),total.sum(),low.get(),high.get(),maxPalette.get());
        System.out.println(stats);
        long[] totals=new long[256];
        try(var f=Files.newBufferedWriter(out.resolve("states.tsv"))) {
            for(int i=1;i<Architecture.size;i++)if(counts[i].sum()>0) {
                totals[Architecture.material[i]]+=counts[i].sum();
                f.write(Architecture.states[i]+"\t"+counts[i].sum()+"\n");
            }
        }
        try(var f=Files.newBufferedWriter(out.resolve("blocks.tsv"))) {
            f.write(stats+"\n");
            for(int i=1;i<Campus.blocks.size();i++) f.write(Campus.blocks.get(i)+"\t"+totals[i]+"\n");
        }
    }
}
