import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.writer.io.FileDataStore;
import com.android.tools.smali.dexlib2.writer.pool.DexPool;
import java.io.File;
import java.util.HashSet;

// Build-time only. Reject any class outside the explicit SDK list for this DEX.
final class LocalReporting {
    private static final String PREFIX = "Lcom/google/firebase/crashlytics/";
    private static final java.util.Set<String> REPORTING = java.util.Set.of(
        PREFIX + "ndk/FirebaseCrashlyticsNdk;",
        PREFIX + "FirebaseCrashlytics;", PREFIX + "internal/common/CrashlyticsCore;",
        PREFIX + "internal/common/DataCollectionArbiter;");

    public static void main(String[] args) throws Exception {
        var TYPES = new HashSet<>(REPORTING);
        switch (args[3]) {
            case "baseline" -> {}
            case "5" -> {
                TYPES.add("Lcom/google/firebase/analytics/FirebaseAnalytics;");
                TYPES.add("Lcom/google/firebase/remoteconfig/FirebaseRemoteConfig;");
                TYPES.add("Lcom/google/firebase/messaging/FirebaseMessaging;");
                TYPES.add("Lcom/google/android/ump/UserMessagingPlatform;");
            }
            case "6" -> { TYPES.clear(); TYPES.add("Lcom/tapjoy/Tapjoy;"); }
            default -> throw new IllegalArgumentException("unknown group");
        }
        var original = DexFileFactory.loadDexFile(args[0], null);
        var adapter = DexFileFactory.loadDexFile(args[1], null);
        var pool = new DexPool(original.getOpcodes());
        var names = new HashSet<String>();
        for (var c : original.getClasses()) {
            if (!names.add(c.getType())) throw new IllegalArgumentException("duplicate class");
            if (!TYPES.contains(c.getType())) pool.internClass(c);
        }
        if (!names.containsAll(TYPES) || adapter.getClasses().size() != TYPES.size())
            throw new IllegalArgumentException("unexpected SDK layout");
        for (var replacement : adapter.getClasses()) {
            if (!TYPES.contains(replacement.getType())) throw new IllegalArgumentException("wrong class");
            pool.internClass(replacement);
        }
        var out = new FileDataStore(new File(args[2]));
        try { pool.writeTo(out); } finally { out.close(); }
        var result = DexFileFactory.loadDexFile(args[2], null);
        for (var c : result.getClasses()) {
            if (!names.remove(c.getType())) throw new IllegalStateException("extra class");
        }
        if (!names.isEmpty()) throw new IllegalStateException("missing classes");
        System.out.println("Checked " + result.getClasses().size() + " class names");
    }
}
