import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.writer.io.FileDataStore;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;

/** Offline lab only. Never remove Unity player, local bridges or asset delivery. */
public class StripAds {
    public static void main(String[] args) throws Exception {
        var prefixes = Files.readAllLines(Path.of(args[0])).stream()
            .filter(s -> !s.isBlank()).map(s -> "L" + s + "/").toList();
        for (int i = 1; i < args.length; i++) {
            var src = DexFileFactory.loadDexFile(args[i], null);
            var pool = new DexPool(src.getOpcodes());
            var keep = new HashSet<String>();
            int removed = 0;
            for (var c : src.getClasses()) {
                if (prefixes.stream().anyMatch(c.getType()::startsWith)) {
                    removed++;
                    continue;
                }
                if (!keep.add(c.getType())) throw new IllegalStateException("duplicate type");
                pool.internClass(c);
            }
            if (keep.isEmpty()) throw new IllegalStateException("empty dex");
            if (removed == 0) continue;
            var dest = new File(args[i] + ".local");
            var store = new FileDataStore(dest);
            try { pool.writeTo(store); } finally { store.close(); }
            for (var c : DexFileFactory.loadDexFile(dest, null).getClasses())
                if (!keep.remove(c.getType())) throw new IllegalStateException("unexpected type");
            if (!keep.isEmpty()) throw new IllegalStateException("lost unrelated types");
            System.out.println(new File(args[i]).getName()+" removed="+removed);
        }
    }
}
