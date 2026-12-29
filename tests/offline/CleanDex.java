import com.android.tools.smali.dexlib2.*;
import com.android.tools.smali.dexlib2.iface.*;
import com.android.tools.smali.dexlib2.rewriter.*;
import com.android.tools.smali.dexlib2.writer.io.FileDataStore;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.nio.file.*;
import java.util.*;

class CleanDex {
    static final String CAS="Lcom/google/android/gms/internal/ads/zzhaq$zzd$$ExternalSyntheticBackportWithForwarding0;";
    static final String HELPER="Lorg/retrodroid/offline/AtomicBackport;";
    static final String GUAVA="Lcom/google/common/util/concurrent/AbstractFuture$UnsafeAtomicHelper;";
    static final String BILL="Lcom/madfingergames/billing/BillingManager;";
    static final String CB="Lcom/madfingergames/billing/UnityCallback;";
    static Set<String> api(ClassDef c) {
        var result=new TreeSet<String>();
        for(var m:c.getMethods()) if((m.getAccessFlags()&1)!=0)
            result.add((m.getAccessFlags()&8)+" "+m);
        return result;
    }
    public static void main(String[] args) throws Exception {
        var plan=Files.readAllBytes(Path.of(args[0]));
        if(!HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(plan))
                .equals("780a5a13ffecdcfe524f30aa4c90beede4dd34cc9e97aff01b64116d99fa5a15"))
            throw new IllegalStateException("Unreviewed deletion plan");
        var drop=new HashSet<>(Files.readAllLines(Path.of(args[0])));
        var stock=LinkAudit.load(args[1]);
        var bridge=LinkAudit.load(args[2]).get(BILL);
        if(!api(stock.get(BILL)).equals(api(bridge)) || (stock.get(CB).getAccessFlags()&512)==0)
            throw new IllegalStateException("Unity bridge ABI mismatch");
        var rw=new DexRewriter(new RewriterModule(){
            @Override public Rewriter<String> getTypeRewriter(Rewriters r){
                return s->CAS.equals(s)?HELPER:s;
            }
        }).getClassDefRewriter();
        int fixed=0;
        for(int i=3;i<args.length;i++){
            var dex=DexFileFactory.loadDexFile(args[i],null);
            var pool=new DexPool(dex.getOpcodes());
            int n=0;
            boolean changed=false;
            for(var c:dex.getClasses()){
                String t=c.getType();
                if(drop.remove(t)){
                    changed=true;
                    if(t.equals(BILL)){ pool.internClass(bridge); n++; }
                }else if(t.equals(GUAVA)){
                    changed=true;
                    pool.internClass(rw.rewrite(stock.get(CAS)));
                    pool.internClass(rw.rewrite(c));
                    fixed++; n+=2;
                }else {pool.internClass(c);n++;}
            }
            if(n==0) throw new IllegalStateException("empty "+args[i]);
            if(!changed) continue;
            var dest=new FileDataStore(new java.io.File(args[i]+".local"));
            try{pool.writeTo(dest);}finally{dest.close();}
        }
        if(!drop.isEmpty() || fixed!=1) throw new IllegalStateException("Incomplete cleanup");
    }
}
