import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;

/** Pack entire desk-and-seat assemblies. Keep the original floor, heading,
 * portal clearance, and at most one cell of adjustment on each axis. */
final class Furniture extends Campus {
    record Cell(int x,int z) {}
    record Fit(int x,int z,long[] space) {}
    static final int[][] shifts={{0,0},{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}};
    static final class Item {
        final Architecture.Placement p;
        final String site;
        final int index;
        final List<Fit> options=new ArrayList<>();
        Fit fit;
        Item(Architecture.Placement p,String site,int index) {
            this.p=p;this.site=site;this.index=index;
        }
        void candidates() {
            Set<Cell> area=new LinkedHashSet<>();
            for(var run:p.plan().parts())for(int x=run.x();x<=run.a();x++)
                for(int z=run.z();z<=run.c();z++)area.add(new Cell(x,z));
            int y=p.y();
            search:for(var delta:shifts) {
                int u=p.x()+delta[0],v=p.z()+delta[1],j=0;
                long[] reserved=new long[area.size()];
                for(var c:area) {
                    int x=u+c.x,z=v+c.z;
                    if(get(x,y,z)!=0 || get(x,y+1,z)!=0 ||
                       Architecture.grade(x,y,z)>=190 || Architecture.grade(x,y+1,z)>=190 ||
                       !Architecture.state(x,y-1,z).isSolidRender())continue search;
                    reserved[j++]=BlockPos.asLong(x,y,z);
                }
                options.add(new Fit(u,v,reserved));
            }
        }
    }
    final List<Item> items=new ArrayList<>();
    final Map<Long,Item> occupied=new HashMap<>();

    void assign(Item i,Fit next) {
        if(i.fit!=null)for(long pos:i.fit.space)occupied.remove(pos);
        i.fit=next;
        if(next!=null)for(long pos:next.space)
            if(occupied.put(pos,i)!=null)throw new IllegalStateException("Overlapping furniture");
    }
    // Try a short chain of one-neighbour moves. Roll back a failed chain
    // completely so the next solution can keep the original seats.
    boolean place(Item item,int depth,Set<Item> chain) {
        for(var fit:item.options) {
            Item neighbour=null;
            boolean conflict=false;
            for(long pos:fit.space) {
                var other=occupied.get(pos);
                if(other==null)continue;
                if(depth==0 || chain.contains(other) || (neighbour!=null && other!=neighbour)) {
                    conflict=true; break;
                }
                neighbour=other;
            }
            if(conflict)continue;
            if(neighbour==null) { assign(item,fit);return true; }
            var old=neighbour.fit;
            assign(neighbour,null);
            assign(item,fit);
            chain.add(item);
            if(place(neighbour,depth-1,chain))return true;
            chain.remove(item);
            assign(item,null);
            assign(neighbour,old);
        }
        return false;
    }

    void install(Path out,BufferedWriter log)throws IOException {
        for(var item:items)item.candidates();
        // Reserve all exact matches before testing alternative positions.
        for(var item:items)if(!item.options.isEmpty()) {
            var f=item.options.getFirst();
            if(f.x==item.p.x() && f.z==item.p.z() && Arrays.stream(f.space).noneMatch(occupied::containsKey))
                assign(item,f);
        }
        for(int depth=0;depth<=4;depth++)
            for(var item:items)if(item.fit==null)place(item,depth,new HashSet<>());
        try(var changes=Files.newBufferedWriter(out.resolve("furniture.tsv"))) {
            changes.write("owner\tfloor\tfamily\tx\ty\tz\tdx\tdz\tresult\n");
            for(var i:items) {
                var p=i.p;
                String family=p.plan().family();
                int x=i.fit==null?p.x():i.fit.x, z=i.fit==null?p.z():i.fit.z;
                int made=0;
                if(i.fit!=null)for(var run:p.plan().parts())
                    for(int u=run.x();u<=run.a();u++)for(int v=run.z();v<=run.c();v++)
                    for(int h=run.y();h<=run.b();h++) {
                        if(!Architecture.place(p.plan(),run,x+u,p.y()+h,z+v))
                            throw new IOException("Partial "+family+" at "+x+" "+p.y()+" "+z);
                        made++;
                    }
                Architecture.stat(family+(made==0?"_skipped":"_placed"));
                log.write(i.site+"\t"+p.owner()+"\t"+p.level()+"\t"+family+"\t"+x+"\t"+p.y()+"\t"+z+
                          "\t"+p.plan().facing()+"\t"+i.index+"\t"+made+"\n");
                if(made==0 || x!=p.x() || z!=p.z()) {
                    String state=made>0?"adjusted":i.options.isEmpty()?"no_clearance":"overlap";
                    changes.write(p.owner()+"\t"+p.level()+"\t"+family+"\t"+p.x()+"\t"+p.y()+"\t"+p.z()+
                                  "\t"+(x-p.x())+"\t"+(z-p.z())+"\t"+state+"\n");
                }
            }
        }
    }

    void verify() throws IOException {
        for(var i:items) {
            if(i.fit==null)throw new IOException("Check omitted "+i.p.plan().family()+" in furniture.tsv");
            for(var run:i.p.plan().parts())
                for(int u=run.x();u<=run.a();u++)for(int v=run.z();v<=run.c();v++)
                for(int h=run.y();h<=run.b();h++) {
                    int x=i.fit.x+u,y=i.p.y()+h,z=i.fit.z+v;
                    if(Architecture.grade(x,y,z)!=190 || get(x,y,z)!=Architecture.material[run.key()] ||
                       (h==0 && !Architecture.state(x,y-1,z).isSolidRender()))
                        throw new IOException("Incomplete "+i.p.plan().family()+" at "+x+" "+y+" "+z);
                }
            Architecture.stat(i.p.plan().family()+"_checked");
        }
    }
}
