import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** A dry-footed, two-block player who can step or jump one block at a time. */
final class Survey extends Walking {
    static int reach(Point from,Point to) {
        int margin=Math.abs(from.z()-to.z())>600 ? 256 : 64;
        var bounds=Bounds.around(List.of(from,to),margin,14);
        var visited=new HashSet<Point>();
        var q=new ArrayDeque<Point>();
        int steps=0;
        q.add(from); visited.add(from);
        while(!q.isEmpty()) {
            for(int i=q.size();i>0;i--) {
                var a=q.remove();
                if(a.equals(to)) return steps;
                for(int d=0;d<4;d++) {
                    for(int dy=-1;dy<=1;dy++) {
                        var p=a.move(DX[d],dy,DZ[d]);
                        if(!bounds.contains(p) || !walk(p.x(),p.y(),p.z()) || cost(a,p)<0)continue;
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
        Rooms.test(source,out,spots,blocked);
        try(var file=Files.newBufferedWriter(out.resolve("walks.tsv"))) {
            for(String pair:List.of("PortalD Hillside","PortalD Truss","Bridge Flight",
                    "Third Stacks","Hall Audience","FiveFront FiveLobby","FiveLobby FiveHall",
                    "Flight Third","Third Gate","Gate MineFront","PortalD Flight",
                    "FiveHall FiveClub","FiveHall FiveRoom","EightFront EightLobby","EightLobby EightHall",
                    "EightHall EightClub","EightHall EightRoom","BookDoors BookHall","BookHall BookRows",
                    "MineFront MineHall","MineHall MineStair","MineHall MineCorridor","MineCorridor Mine218",
                    "MineCorridor Mine223","PeachHall PeachLounge",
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
