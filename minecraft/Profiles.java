import java.io.*;
import java.nio.file.*;
import java.util.*;
import static java.lang.Math.*;

/** Compare the sampled centreline to a continuous route within one metre.
 * Keep the bridge and underpass distinct by testing the expected elevation.
 * The wide, oblique terrain transects are diagnostics, not all footpaths. */
final class Profiles extends Walking {
    static final Set<String> required=Set.of("MineYard","MineGate","WestRoad","WestReturn",
            "MidNorth","MidSouth","Yudai","CentreRamp","PeachGrade","PeachSteps",
            "HouhuNorth","Crossing","Zhizhi","Bridge");
    record Sample(double x,double h,double z,String line) {}
    static double feet(Point p) {
        return p.y()-(slab(p.x(),p.y()-1,p.z())?.5:0);
    }
    static String floorInfo(Point p) {
        int x=p.x(),y=p.y()-1,z=p.z();
        return x+","+y+","+z+":"+Architecture.grade(x,y,z)+":"+blocks.get(get(x,y,z));
    }
    // Only ask how far a detour might be when the strict test fails. Preserve
    // the original two landings and height tolerance; never replace that test.
    static void detour(String key,List<Sample> line,Point first,Point last,BufferedWriter log)throws IOException {
        Map<Point,Double> distances=new HashMap<>();
        for(int m:new int[]{3,6}) {
            int r=(int)(m*SCALE);
            for(var s:line) {
                int x=(int)floor(s.x),z=(int)floor(s.z),y=(int)round(s.h);
                for(int u=x-r;u<=x+r;u++)for(int v=z-r;v<=z+r;v++) {
                    double d=hypot(u+.5-s.x,v+.5-s.z)/SCALE;
                    if(d>m || (m==6 && d<=3.))continue;
                    for(int j=y-1;j<=y+2;j++)if(walk(u,j,v)) {
                        var p=new Point(u,j,v);
                        if(abs(feet(p)-s.h)<=1.5)distances.merge(p,d,Math::min);
                    }
                }
            }
            Set<Point> band=distances.keySet();
            Visit path=paths(first,List.of(last),Bounds.around(band,0,0),band::contains).get(last);
            double far=0;
            for(Visit t=path;t!=null;t=t.prev())far=max(far,distances.get(t.at()));
            log.write(key+"\t"+m+"\t"+(path==null?"-1\t-1\t-":
                    path.steps()+"\t"+path.jumps()+"\t"+(ceil(far*100)/100.))+"\n");
            if(path!=null)break;
        }
    }
    static void audit(Path source,Path out)throws IOException {
        Map<String,List<Sample>> profiles=new LinkedHashMap<>();
        for(String line:Files.readAllLines(source.resolve("routes.tsv"))) {
            String[] a=line.split("\t");
            double x=SCALE*Double.parseDouble(a[1]),z=-SCALE*Double.parseDouble(a[2]);
            double h=height(Double.parseDouble(a[3]));
            profiles.computeIfAbsent(a[0],k->new ArrayList<>()).add(new Sample(x,h,z,line));
        }
        var failures=new TreeSet<>(required);
        try(var stats=Files.newBufferedWriter(out.resolve("routes.tsv"));
            var miss=Files.newBufferedWriter(out.resolve("miss.tsv"));
            var extra=Files.newBufferedWriter(out.resolve("detours.tsv"));
            var profile=Files.newBufferedWriter(out.resolve("profiles.tsv"));
            var issues=Files.newBufferedWriter(out.resolve("risers.tsv"))) {
            profile.write("route\tsamples\texact\tnear\tcompared_edges\tfull_risers\tpath_steps\tpath_risers\n");
            issues.write("route\tmethod\tfrom_floor\tto_floor\n");
            extra.write("route\tband_m\tsteps\tfull_risers\tfurthest_sample_distance_m\n");
            for(var entry:profiles.entrySet()) {
                String key=entry.getKey();
                var line=entry.getValue();
                var band=new HashSet<Point>();
                Point first=null,last=null,previous=null;
                int exact=0,near=0,edges=0,risers=0;
                for(var s:line) {
                    int x=(int)floor(s.x),z=(int)floor(s.z),y=(int)round(s.h);
                    Point center=null,closest=null;
                    boolean nearby=false;
                    double best=Double.POSITIVE_INFINITY;
                    for(int dx=-2;dx<=2;dx++)for(int dz=-2;dz<=2;dz++) {
                        double d=hypot(x+.5+dx-s.x,z+.5+dz-s.z);
                        if(d>2.)continue;
                        for(int j=y-1;j<=y+2;j++) {
                            if(!walk(x+dx,j,z+dz))continue;
                            var p=new Point(x+dx,j,z+dz);
                            double dy=abs(feet(p)-s.h);
                            if(dy>1.5)continue;
                            band.add(p);
                            if(abs(dx)<=1 && abs(dz)<=1)nearby=true;
                            if(d+dy*2<best) { closest=p;best=d+dy*2; }
                            if(dx==0 && dz==0 && (center==null || dy<abs(feet(center)-s.h)))center=p;
                        }
                    }
                    if(center!=null && abs(feet(center)-s.h)<=.50001)exact++;
                    if(nearby)near++;
                    else miss.write(s.line+"\n");
                    if(s==line.getFirst())first=closest;
                    last=closest;
                    if(previous!=null && center!=null &&
                            abs(center.x()-previous.x())+abs(center.z()-previous.z())==1) {
                        edges++;
                        if(cost(previous,center)==1) {
                            risers++;
                            issues.write(key+"\tline\t"+floorInfo(previous)+"\t"+floorInfo(center)+"\n");
                        }
                    }
                    previous=center;
                }
                Visit v=null;
                if(first!=null && last!=null) {
                    var reached=paths(first,List.of(last),Bounds.around(band,0,0),band::contains);
                    v=reached.get(last);
                    if(v==null) {
                        detour(key,line,first,last,extra);
                        var nearEnd=reached.keySet().stream().min(Comparator.comparingDouble(
                            p->hypot(p.x()-line.getLast().x(),p.z()-line.getLast().z()))).orElseThrow();
                        var next=band.stream().filter(p->!reached.containsKey(p)).min(Comparator.comparingDouble(
                            p->hypot(p.x()-nearEnd.x(),p.z()-nearEnd.z()))).orElseThrow();
                        issues.write(key+"\tgap\t"+floorInfo(nearEnd)+"\t"+floorInfo(next)+"\n");
                    }
                } else issues.write(key+"\tendpoint\t"+first+"\t"+last+"\n");
                if(v!=null && v.jumps()==0 && near==line.size())failures.remove(key);
                for(Visit t=v;t!=null && t.prev()!=null;t=t.prev())
                    if(t.jumps()>t.prev().jumps())
                        issues.write(key+"\tpath\t"+floorInfo(t.prev().at())+"\t"+floorInfo(t.at())+"\n");
                String basic=key+"\t"+line.size()+"\t"+exact+"\t"+near;
                stats.write(basic+"\n");
                profile.write(basic+"\t"+edges+"\t"+risers+"\t"+
                        (v==null?"-1\t-1":v.steps()+"\t"+v.jumps())+"\n");
            }
        }
        if(!failures.isEmpty())throw new IOException("Unverified walking corridor: "+failures);
    }
}
