package com.google.firebase.crashlytics;

import android.util.Log;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;

/** Local-only application adapter. Never retain messages, IDs or exception data. */
public final class FirebaseCrashlytics {
    // Unity 12.10.1 also resolves this field and the arbiter via JNI.
    private final com.google.firebase.crashlytics.internal.common.CrashlyticsCore core =
        new com.google.firebase.crashlytics.internal.common.CrashlyticsCore();
    private static final FirebaseCrashlytics LOCAL = new FirebaseCrashlytics();
    private FirebaseCrashlytics() {
        Log.i("DTLocal", "Crash reporting disabled");
    }
    public static FirebaseCrashlytics getInstance() { return LOCAL; }
    public boolean isCrashlyticsCollectionEnabled() { return false; }
    public void setCrashlyticsCollectionEnabled(boolean enabled) {}
    public void setCrashlyticsCollectionEnabled(Boolean enabled) {}
    public void setCustomKey(String key, boolean value) {}
    public void setCustomKey(String key, double value) {}
    public void setCustomKey(String key, float value) {}
    public void setCustomKey(String key, int value) {}
    public void setCustomKey(String key, long value) {}
    public void setCustomKey(String key, String value) {}
    public void setCustomKeys(CustomKeysAndValues values) {}
    public void setUserId(String id) {}
    public void log(String text) {}
    public void recordException(Throwable exception) {}
    public void recordException(Throwable exception, CustomKeysAndValues values) {}
    public boolean didCrashOnPreviousExecution() { return false; }
    public Task checkForUnsentReports() { return Tasks.forResult(Boolean.FALSE); }
    public void deleteUnsentReports() {}
    public void sendUnsentReports() {}
}
