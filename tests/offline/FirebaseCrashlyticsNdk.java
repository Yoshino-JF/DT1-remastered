package com.google.firebase.crashlytics.ndk;

// Unity calls this separately. Leave platform crash handling alone.
public final class FirebaseCrashlyticsNdk {
    private static final FirebaseCrashlyticsNdk LOCAL = new FirebaseCrashlyticsNdk();
    private FirebaseCrashlyticsNdk() {}
    public static FirebaseCrashlyticsNdk getInstance() { return LOCAL; }
    public void installSignalHandler() {}
    public boolean hasCrashDataForCurrentSession() { return false; }
    public boolean hasCrashDataForSession(String session) { return false; }
}
