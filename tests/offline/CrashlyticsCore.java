package com.google.firebase.crashlytics.internal.common;

public final class CrashlyticsCore {
    private final DataCollectionArbiter dataCollectionArbiter = new DataCollectionArbiter();
    public void logFatalException(Throwable error) {}
}
