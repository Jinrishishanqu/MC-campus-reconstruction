import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** A dry-footed, two-block player who can step or jump one block at a time. */
final class Survey extends Campus {
    static boolean walk(int x,int y,int z) {
        int floor=get(x,y-1,z);
        return floor!=0 && floor!=WATER && (Architecture.support(floor) || blocks.get(floor).endsWith("_stairs"))
                && get(x,y,z)==0 && get(x,y+1,z)==0;
    }
    record Point(int x,int y,int z) {}
    static int reach(Point from,Point to) {
        int margin=Math.abs(from.z-to.z)>600 ? 256 : 64;
        int x0=Math.min(from.x,to.x)-margin,x1=Math.max(from.x,to.x)+margin;
        int z0=Math.min(from.z,to.z)-margin,z1=Math.max(from.z,to.z)+margin;
        int y0=Math.min(from.y,to.y)-10,y1=Math.max(from.y,to.y)+14;
        var visited=new HashSet<Point>();
        var q=new ArrayDeque<Point>();
        int steps=0;
        q.add(from); visited.add(from);
        while(!q.isEmpty()) {
            for(int i=q.size();i>0;i--) {
                var a=q.remove();
                if(a.equals(to)) return steps;
                for(int d=0;d<4;d++) {
                    int x=a.x+DX[d],z=a.z+DZ[d];
                    if(x<x0 || x>x1 || z<z0 || z>z1)continue;
                    for(int y=a.y-1;y<=a.y+1;y++) {
                        if(y<y0 || y>y1 || !walk(x,y,z))continue;
                        if(y>a.y && get(a.x,a.y+2,a.z)!=0) continue;
                        if(y<a.y && get(x,y+2,z)!=0) continue;
                        var p=new Point(x,y,z);
                        if(visited.add(p))q.add(p);
                    }
                }
            }
            steps++;
        }
        return -1;
    }
    static void test(Path source,Path out) throws IOException {
        Map<String,Point> spots=new HashMap<>();
        for(String s:Files.readAllLines(out.resolve("spots.tsv"))) {
            String[] a=s.split("\t");
            spots.put(a[0],new Point(Integer.parseInt(a[1]),Integer.parseInt(a[2]),Integer.parseInt(a[3])));
        }
        var blocked=new ArrayList<String>();
        try(var file=Files.newBufferedWriter(out.resolve("walks.tsv"))) {
            for(String pair:List.of("PortalD Hillside","PortalD Truss","Bridge Flight",
                    "Third Stacks","Hall Audience","FiveFront FiveLobby","FiveLobby FiveHall",
                    "Flight Third","Third Gate","Gate MineFront","PortalD Flight",
                    "FiveHall FiveClub","FiveHall FiveRoom","EightFront EightLobby","EightLobby EightHall",
                    "EightHall EightClub","EightHall EightRoom","BookDoors BookHall","BookHall BookRows",
                    "MineFront MineHall","MineHall MineStair","MineHall MineCorridor","MineCorridor Mine218",
                    "ChemOldFront ChemOldHall","ChemOldHall ChemOldStair","PeachLobby PeachHall",
                    "Match UpperRow","GeoFoyer Fossil","Preface SandTable")) {
                String[] p=pair.split(" ");
                int steps=reach(spots.get(p[0]),spots.get(p[1]));
                file.write(p[0]+"\t"+p[1]+"\t"+steps+"\n");
                if(steps<0) blocked.add(pair);
            }
        }
        if(!blocked.isEmpty())throw new IOException("No walking route: "+blocked);
        Map<String,int[]> stats=new LinkedHashMap<>();
        try(var w=Files.newBufferedWriter(out.resolve("miss.tsv"))) {
            for(String line:Files.readAllLines(source.resolve("routes.tsv"))) {
                String[] a=line.split("\t");
                double x=SCALE*Double.parseDouble(a[1]),z=-SCALE*Double.parseDouble(a[2]);
                double y=height(Double.parseDouble(a[3]));
                int[] count=stats.computeIfAbsent(a[0],k->new int[3]);
                count[0]++;
                if(walk((int)Math.floor(x),(int)Math.round(y),(int)Math.floor(z))) count[1]++;
                int[] p=stand(x,y,z,1);
                if(p!=null && Math.abs(y-p[1])<=1.5) count[2]++;
                else w.write(line+"\n");
            }
        }
        try(var w=Files.newBufferedWriter(out.resolve("routes.tsv"))) {
            for(var e:stats.entrySet()) {
                int[] n=e.getValue();
                w.write(e.getKey()+"\t"+n[0]+"\t"+n[1]+"\t"+n[2]+"\n");
            }
        }
    }
}
