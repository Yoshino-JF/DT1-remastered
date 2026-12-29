import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.iface.*;
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction;
import com.android.tools.smali.dexlib2.iface.reference.*;
import java.util.*;
import java.io.File;

// Compare direct DEX references with definitions removed since the original release.
// A hit is a review candidate, not proof of runtime reachability.
class LinkAudit {
    static Map<String,ClassDef> load(String path) throws Exception {
        var dex = DexFileFactory.loadDexContainer(new File(path), null);
        var classes = new HashMap<String,ClassDef>();
        for (String name : dex.getDexEntryNames())
            for (var c : dex.getEntry(name).getDexFile().getClasses())
                classes.putIfAbsent(c.getType(),c); // baseline contains repeated package annotations
        return classes;
    }
    static String key(Reference ref) {
        String name=ref.toString();
        return name.substring(name.indexOf("->")+2);
    }
    static Set<String> members(ClassDef c) {
        var s = new HashSet<String>();
        if(c!=null) {
            for(var m:c.getMethods()) s.add(key(m));
            for(var f:c.getFields()) s.add(key(f));
        }
        return s;
    }
    public static void main(String[] args) throws Exception {
        var original = load(args[0]);
        var current = load(args[1]);
        if(args.length==4 && args[2].equals("--plan")) {
            var removed = new TreeSet<String>();
            for(;;) {
                var bad = scan(original,current,true);
                bad.remove("Lcom/google/common/util/concurrent/AbstractFuture$UnsafeAtomicHelper;");
                if(bad.isEmpty()) break;
                removed.addAll(bad);
                current.keySet().removeAll(bad);
            }
            java.nio.file.Files.write(java.nio.file.Path.of(args[3]),removed);
            return;
        }
        if(args.length==3) {
            for(var c:original.values()) if(c.getType().startsWith(args[2])) {
                for(var m:c.getMethods()) if((m.getAccessFlags()&1)!=0)
                    System.out.println(c.getType()+" "+m.getAccessFlags()+" "+key(m));
            }
            return;
        }
        scan(original,current,false);
    }
    static Set<String> scan(Map<String,ClassDef> original,Map<String,ClassDef> current, boolean plan) {
        var lost = new HashMap<String,Set<String>>();
        for(var c:original.values()) {
            var now = current.get(c.getType());
            if(now==null) continue;
            var removed = members(c);
            removed.removeAll(members(now));
            if(!removed.isEmpty()) lost.put(c.getType(),removed);
        }
        var hits = new TreeSet<String>();
        var calls = new HashMap<String,Set<String>>();
        var roots = new TreeSet<String>();
        var direct = new TreeSet<String>();
        for(var c:current.values()) for(var m:c.getMethods()) {
            String owner = c.getType();
            if((owner.startsWith("Lcom/madfingergames/") && !owner.contains("/billing/"))
                    || owner.startsWith("Lorg/retrodroid/") || owner.startsWith("Lcom/unity3d/player/")
                    || owner.startsWith("Lcom/google/unity/ump/")) roots.add(m.toString());
            var impl = m.getImplementation();
            if(impl==null) continue;
            for(var i:impl.getInstructions()) if(i instanceof ReferenceInstruction ri) {
                var ref = ri.getReference();
                String type;
                if(ref instanceof MethodReference r) type=r.getDefiningClass();
                else if(ref instanceof FieldReference r) type=r.getDefiningClass();
                else if(ref instanceof TypeReference r) type=r.getType();
                else continue;
                if(ref instanceof MethodReference && current.containsKey(type))
                    calls.computeIfAbsent(m.toString(),k -> new HashSet<>()).add(ref.toString());
                if(original.containsKey(type) && (!current.containsKey(type) ||
                    (lost.containsKey(type) && !(ref instanceof TypeReference) && lost.get(type).contains(key(ref)))))
                {
                    hits.add(c.getType()+" "+m.getName()+" -> "+ref);
                    direct.add(m.toString());
                }
            }
        }
        if(!plan) {
            System.out.println("original="+original.size()+" current="+current.size()+" changed="+lost.size()+" references="+hits.size());
            hits.forEach(System.out::println);
        }
        var queue = new ArrayDeque<>(roots);
        var visited = new HashSet<>(roots);
        while (!queue.isEmpty()) {
            var caller = queue.remove();
            for(String target : calls.getOrDefault(caller, Collections.emptySet()))
                if(visited.add(target)) queue.add(target);
        }
        direct.retainAll(visited);
        // A class can fail to load even without a direct call to a missing member.
        var active = new HashSet<String>();
        for (String m : visited) active.add(m.substring(0,m.indexOf("->")));
        var parents = new ArrayDeque<>(active);
        while (!parents.isEmpty()) {
            var cls = current.get(parents.remove());
            if (cls==null) continue;
            var bases = new ArrayList<>(cls.getInterfaces());
            if(cls.getSuperclass()!=null) bases.add(cls.getSuperclass());
            for(String t:bases) if(current.containsKey(t) && active.add(t)) parents.add(t);
        }
        var structural = new TreeSet<String>();
        var live = new TreeSet<String>();
        for(var cls:current.values()) {
            var owner = cls.getType();
            java.util.function.BiConsumer<String,String> check = (kind,raw) -> {
                if(raw==null) return;
                String t=raw.substring(raw.lastIndexOf('[')+1);
                if(original.containsKey(t) && !current.containsKey(t)) {
                    String line=owner+" "+kind+" -> "+t;
                    structural.add(line);
                    if(active.contains(owner)) live.add(line);
                }
            };
            check.accept("extends",cls.getSuperclass());
            for(String t:cls.getInterfaces()) check.accept("implements",t);
            for(var f:cls.getFields()) check.accept("field",f.getType());
            for(var m:cls.getMethods()) {
                check.accept("return",m.getReturnType());
                for(var p:m.getParameterTypes()) check.accept("param",p.toString());
            }
        }
        if(plan) {
            var bad = new TreeSet<String>();
            for(var lines:List.of(hits,structural)) for(String line:lines) bad.add(line.substring(0,line.indexOf(';')+1));
            return bad;
        }
        System.err.println("structural pairs="+structural.size()+" scanned active classes="+active.size()+" active pairs="+live.size());
        structural.forEach(System.out::println);
        live.stream().limit(6).forEach(System.err::println);
        if(!live.isEmpty()) throw new IllegalStateException("Review active class dependencies");
        System.err.println("roots="+roots.size()+" direct graph="+visited.size()+" flagged methods="+direct.size());
        direct.stream().limit(8).forEach(System.err::println);
        if (!direct.isEmpty()) throw new IllegalStateException("Review reachable references");
        return Set.of();
    }
}
