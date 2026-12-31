import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Test all campus interior viewpoints, plus mandatory landings in the
 * sample itinerary. Detached halls and specimen close-ups are not rooms. */
final class Rooms extends Walking {
    static final Map<String,String> start=Map.ofEntries(
        Map.entry("218454589","MineHall"), Map.entry("476828024","PeachLobby"),
        Map.entry("382863566","Second"), Map.entry("1029393709","EarthCourt"),
        Map.entry("382863608","FiveLobby"), Map.entry("383029265","EightLobby"),
        Map.entry("791601351","BookHall"), Map.entry("1029393708","GeoFoyer"),
        Map.entry("382877671","ChemOldHall"), Map.entry("382863602","Foyer"),
        Map.entry("382786880","TeachLobby"), Map.entry("382796822","TeachCourt"),
        Map.entry("382796818","TeachSouth"), Map.entry("381902395","TeachCD"));
    static final String[][] legs={
        {"MineFront","MineEntry"},{"MineEntry","MineHall"},{"MineHall","MineStair"},
        {"MineStair","MineLanding"},{"MineLanding","MineUpper"},{"MineUpper","MineCorridor"},
        {"MineCorridor","Mine218"},{"MineCorridor","Mine223"},{"PeachHall","PeachLounge"},
        {"GateA","AThreshold"},{"AThreshold","TeachLobby"},{"TeachLobby","UpA1"},
        {"UpA1","TurnA1"},{"TurnA1","TopA1"},{"TopA1","UpA2"},
        {"UpA2","TurnA2"},{"TurnA2","TopA2"},{"TopA2","TeachAisle"},
        {"TeachAisle","TeachRoom"},{"TeachAisle","A3Cross"},{"A3Cross","TeachAB"},
        {"TeachAB","B3East"},{"B3East","TeachCourt"},{"TeachCourt","TeachBoard"},
        {"TeachCourt","B3Main"},{"B3Main","B3South"},{"B3South","TeachBC"},
        {"TeachBC","C3North"},{"C3North","TeachSouth"},{"TeachSouth","TeachSouthRoom"},
        {"C3North","TopC2"},{"TopC2","TurnC2"},{"TurnC2","UpC2"},{"UpC2","C2South"},
        {"C2South","TeachCD"},{"TeachCD","D2North"},{"D2North","TopD1"},
        {"TopD1","TurnD1"},{"TurnD1","UpD1"},{"UpD1","D1North"},
        {"D1North","TeachArcade"},{"TeachArcade","TeachLecture"},{"TeachArcade","D1Axis"},
        {"D1Axis","D1South"},{"D1South","TeachExit"},{"TeachExit","D1Landing"},
        {"D1Landing","Zhizhi"},{"D1Axis","D1East"},{"D1East","D1Bend0"},{"D1Bend0","D1Bend1"},
        {"D1Bend1","D1Bend2"},{"D1Bend2","D1Bend3"},{"D1Bend3","D1Board"},
        {"D1Board","TeachEast"},{"D1Bend3","D1Bend4"},{"D1Bend4","D1Front"},
        {"D1Front","D1Podium"},{"D1Podium","TeachStage"}};

    static Visit route(Point a,Point b) {
        return paths(a,List.of(b),Bounds.around(List.of(a,b),10,2)).get(b);
    }
    static void test(Path source,Path out,Map<String,Point> spots,List<String> blocked)throws IOException {
        for(String s:Files.readAllLines(source.resolve("via.tsv"))) {
            String[] a=s.split("\t");
            double x=Double.parseDouble(a[1]),y=Double.parseDouble(a[2]),z=Double.parseDouble(a[3]);
            int[] pos=stand(x,y,z,1);
            if(pos==null || Math.abs(pos[1]-y)>.51)throw new IOException("Missing landing "+a[0]);
            if (spots.putIfAbsent(a[0],new Point(pos[0],pos[1],pos[2]))!=null)
                throw new IOException("Route key also used by a camera or another landing "+a[0]);
        }
        var groups=new LinkedHashMap<String,List<String>>();
        var levels=new HashMap<String,String>();
        for(String line:Files.readAllLines(source.resolve("rooms.tsv"))) {
            String[] a=line.split("\t");
            if(!spots.containsKey(a[2]))throw new IOException("Missing interior spot "+a[2]);
            groups.computeIfAbsent(a[0],k->new ArrayList<>()).add(a[2]);
            levels.put(a[2],a[1]);
        }
        try(var f=Files.newBufferedWriter(out.resolve("rooms.tsv"));
            var rises=Files.newBufferedWriter(out.resolve("room-risers.tsv"))) {
            f.write("owner\tfloor\tfrom\tto\tsteps\tfull_risers\n");
            rises.write("owner\tto\tfrom_floor\tto_floor\n");
            for(var g:groups.entrySet()) {
                String root=start.getOrDefault(g.getKey(),g.getValue().getFirst());
                var pts=new ArrayList<>(g.getValue().stream().map(spots::get).toList());
                pts.add(spots.get(root));
                var visits=paths(spots.get(root),pts,Bounds.around(pts,36,10));
                for(String key:g.getValue()) {
                    Visit v=visits.get(spots.get(key));
                    f.write(g.getKey()+"\t"+levels.get(key)+"\t"+root+"\t"+key+"\t"+
                        (v==null?"-1\t-1":v.steps()+"\t"+v.jumps())+"\n");
                    if(v==null)blocked.add(root+" to "+key);
                    for(var pt=v;pt!=null && pt.prev()!=null;pt=pt.prev())
                        if(pt.jumps()>pt.prev().jumps())
                            rises.write(g.getKey()+"\t"+key+"\t"+Profiles.floorInfo(pt.prev().at())+"\t"+
                                        Profiles.floorInfo(pt.at())+"\n");
                }
            }
        }
        Classrooms.test(source,out,spots.get("TeachLobby"),blocked);
        var doorways=new HashMap<String,Set<Point>>();
        for(String s:Files.readAllLines(source.resolve("portals.tsv"))) {
            String[] a=s.split("\t");
            int x=Integer.parseInt(a[3]),y=Integer.parseInt(a[4]),z=Integer.parseInt(a[5]);
            int r=Integer.parseInt(a[6]),w=Integer.parseInt(a[7]);
            var cells=doorways.computeIfAbsent(a[0],k->new HashSet<>());
            for(int i=0;i<w;i++)cells.add(new Point(x+i*Architecture.NZ[r],y,z-i*Architecture.NX[r]));
        }
        try(var f=Files.newBufferedWriter(out.resolve("itinerary.tsv"));
            var trail=Files.newBufferedWriter(out.resolve("footsteps.tsv"))) {
            f.write("from\tto\tsteps\tfull_risers\tdoor_test\n");
            trail.write("from\tto\tindex\tx\ty\tz\tfull_riser\tfloor\n");
            for(var leg:legs) {
                String from=leg[0],to=leg[1];
                var a=spots.get(from);var b=spots.get(to);
                var v=route(a,b);
                String test="-";
                if(v==null)blocked.add(from+" via "+to);
                else {
                    if(v.jumps()!=0)blocked.add("full riser between "+from+" and "+to);
                    String tag=to.equals("MineEntry")?"MinePortal":to;
                    var doors=doorways.get(tag);
                    if(doors!=null) {
                        // Block the known door cells only in the search graph.
                        // No mutation of the chunk being exported.
                        closed.addAll(doors);
                        try { test=route(a,b)==null?"blocked_as_expected":"bypass"; }
                        finally { closed.clear(); }
                        if(test.equals("bypass"))blocked.add("unexpected bypass at "+tag);
                    } else if(Set.of("MineEntry","Mine223","PeachLounge").contains(to)) {
                        throw new IOException("Missing test door "+tag);
                    }
                    var path=new ArrayDeque<Visit>();
                    for(var p=v;p!=null;p=p.prev())path.push(p);
                    for(var p:path) {
                        Point pt=p.at();
                        trail.write(from+"\t"+to+"\t"+p.steps()+"\t"+pt.x()+"\t"+pt.y()+"\t"+pt.z()+"\t"+
                                (p.prev()==null?0:p.jumps()-p.prev().jumps())+"\t"+
                                blocks.get(get(pt.x(),pt.y()-1,pt.z()))+"\n");
                    }
                }
                f.write(from+"\t"+to+"\t"+(v==null?"-1\t-1":v.steps()+"\t"+v.jumps())+"\t"+test+"\n");
            }
        }
    }
}
