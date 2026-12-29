package com.google.firebase.analytics;

import android.app.Activity;
import android.content.Context;
import android.os.Bundle;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import java.util.Map;

/** The Unity native bridge expects this API even with data collection deactivated. */
public final class FirebaseAnalytics {
    private static final FirebaseAnalytics LOCAL = new FirebaseAnalytics();
    private FirebaseAnalytics() {}
    public static FirebaseAnalytics getInstance(Context ignored) { return LOCAL; }
    public Task getAppInstanceId() { return Tasks.forResult(null); }
    public Task getSessionId() { return Tasks.forResult(null); }
    public String getFirebaseInstanceId() { return null; }
    public void logEvent(String name, Bundle params) {}
    public void setConsent(Map values) {}
    public void setAnalyticsCollectionEnabled(boolean enabled) {}
    public void setCurrentScreen(Activity activity, String name, String type) {}
    public void setDefaultEventParameters(Bundle params) {}
    public void setUserId(String id) {}
    public void setUserProperty(String key, String value) {}
    public void setSessionTimeoutDuration(long ms) {}
    public void resetAnalyticsData() {}
}
