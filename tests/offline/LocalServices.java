package org.retrodroid.offline;

import android.util.Log;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.firebase.components.Component;
import com.google.firebase.components.ComponentRegistrar;
import com.google.firebase.installations.FirebaseInstallationsApi;
import com.google.firebase.installations.internal.FidListener;
import com.google.firebase.installations.internal.FidListenerHandle;
import java.io.IOException;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

/** Local test runtime: no registration, identifiers, tokens or persistent state. */
public final class LocalServices implements ComponentRegistrar, FirebaseInstallationsApi {
    private final AtomicInteger calls = new AtomicInteger();

    public List<Component<?>> getComponents() {
        Log.i("DTLocal", "Offline installations loaded");
        return Collections.singletonList(Component.of(FirebaseInstallationsApi.class, this));
    }

    private Task unavailable(String operation) {
        int count = calls.incrementAndGet();
        if ((count & (count - 1)) == 0) {
            Log.i("DTLocal", operation + " unavailable offline, calls=" + count);
        }
        return Tasks.forException(new IOException("Installations unavailable offline"));
    }
    public Task getId() { return unavailable("id"); }
    public Task getToken(boolean forceRefresh) { return unavailable("registration"); }
    public Task delete() { return unavailable("delete"); }
    public FidListenerHandle registerFidListener(FidListener listener) {
        return new FidListenerHandle() {
            public void unregister() {}
        };
    }
}
