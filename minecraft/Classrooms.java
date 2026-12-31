import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Check access from A's lobby and then stay in the aisle, even where an
 * alternative walk through the corridor and the rear door is possible. */
final class Classrooms extends Walking {
    record Bay(String wing,String storey,String index,Point front,Point middle,Point back) {}
    static Point sample(String[] row,int start) {
        double x=Double.parseDouble(row[start]),y=Double.parseDouble(row[start+1]),z=Double.parseDouble(row[start+2]);
        double best=Double.POSITIVE_INFINITY;
        Point result=null;
        for(int u=(int)Math.floor(x)-1;u<=Math.floor(x)+1;u++)
        for(int v=(int)Math.floor(z)-1;v<=Math.floor(z)+1;v++)
        for(int h=(int)Math.round(y)-1;h<=Math.round(y)+1;h++) {
            if(!walk(u,h,v) || Math.abs(h-y)>.98)continue;
            double error=Math.pow(u+.5-x,2)+Math.pow(v+.5-z,2)+2*Math.pow(h-y,2);
            if(error<best) { best=error;result=new Point(u,h,v); }
        }
        if(result==null)throw new IllegalStateException("No aisle at "+Arrays.toString(row));
        return result;
    }
    static Visit along(Point from,Point to) {
        return paths(from,List.of(to),Bounds.around(List.of(from,to),1,1)).get(to);
    }
    static String xyz(Point p) { return p.x()+","+p.y()+","+p.z(); }
    static int steps(Visit v) { return v==null?-1:v.steps(); }
    static int rises(Visit v) { return v==null?-1:v.jumps(); }

    static void append(List<String> points,Visit end) {
        var order=new ArrayDeque<String>();
        for(Visit v=end;v!=null;v=v.prev())order.push(xyz(v.at()));
        if(!points.isEmpty() && !order.isEmpty())order.removeFirst();
        points.addAll(order);
    }

    // Keep the teaching itinerary on the elevated walkways. Unconstrained
    // shortest paths cut across a lawn and re-enter via an open side court.
    record Link(double x,int y,double half,double z0,double z1) {}
    static java.util.function.Predicate<Point> across(Path source)throws IOException {
        var pairs=new TreeMap<String,List<Link>>();
        for(String row:Files.readAllLines(source.resolve("trusses.tsv"))) {
            String[] p=row.split("\t");
            var link=new Link(Double.parseDouble(p[1]),(int)Math.round(Double.parseDouble(p[4])),
                    Double.parseDouble(p[5]),Double.parseDouble(p[2]),Double.parseDouble(p[3]));
            pairs.computeIfAbsent(p[0],k->new ArrayList<>()).add(link);
        }
        // Abutments are staggered in A and C. Check only the shared interior
        // span so that either side can be entered and left at its own landing.
        var deck=new HashMap<Integer,List<Link>>();
        for(var pair:pairs.values()) {
            int start=(int)Math.ceil(pair.stream().mapToDouble(Link::z0).max().orElseThrow()+5);
            int end=(int)Math.floor(pair.stream().mapToDouble(Link::z1).min().orElseThrow()-5);
            for(int z=start;z<end;z++)deck.put(z,pair);
        }
        return pt->{
            var options=deck.get(pt.z());
            if(options==null)return true;
            for(var link:options)
                if(pt.y()==link.y && Math.abs(pt.x()+.5-link.x)<link.half)return true;
            return false;
        };
    }

    static void test(Path source,Path out,Point lobby,List<String> blocked)throws IOException {
        var bays=new ArrayList<Bay>();
        var ends=new ArrayList<Point>();
        for(var line:Files.readAllLines(source.resolve("aisles.tsv"))) {
            String[] a=line.split("\t");
            var b=new Bay(a[0],a[1],a[2],sample(a,3),sample(a,6),sample(a,9));
            bays.add(b);
            ends.add(b.front);
        }
        ends.add(lobby);
        var reached=paths(lobby,ends,Bounds.around(ends,32,6),across(source));
        try(var f=Files.newBufferedWriter(out.resolve("classrooms.tsv"));
            var lines=Files.newBufferedWriter(out.resolve("class-paths.tsv"))) {
            lines.write("wing\tfloor\tbay\tpath\n");
            f.write("wing\tfloor\tbay\tfront\tmiddle\tback\tfrom_lobby\tto_middle\tto_back\tlobby_rises\tmiddle_rises\tback_rises\n");
            for(var b:bays) {
                Visit v=reached.get(b.front),m=along(b.front,b.middle),r=along(b.middle,b.back);
                f.write(String.join("\t",b.wing,b.storey,b.index,xyz(b.front),xyz(b.middle),xyz(b.back))+
                    "\t"+steps(v)+"\t"+steps(m)+"\t"+steps(r)+"\t"+rises(v)+"\t"+rises(m)+"\t"+rises(r)+"\n");
                var points=new ArrayList<String>();
                append(points,v);append(points,m);append(points,r);
                lines.write(b.wing+"\t"+b.storey+"\t"+b.index+"\t"+String.join(" ",points)+"\n");
                if(rises(v)!=0 || rises(m)!=0 || rises(r)!=0)
                    blocked.add("aisle "+b.wing+" "+b.storey+" "+b.index);
            }
        }
    }
}
