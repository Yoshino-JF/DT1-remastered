package com.google.firebase.messaging;

import android.util.Log;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.firebase.FirebaseApp;
import java.io.IOException;

public final class FirebaseMessaging {
    private static final FirebaseMessaging LOCAL = new FirebaseMessaging();
    private FirebaseMessaging() { Log.i("DTLocal", "Push disabled"); }
    public static FirebaseMessaging getInstance() { return LOCAL; }
    public static FirebaseMessaging getInstance(FirebaseApp app) { return LOCAL; }
    public boolean isAutoInitEnabled() { return false; }
    public void setAutoInitEnabled(boolean enabled) {}
    public boolean deliveryMetricsExportToBigQueryEnabled() { return false; }
    public void setDeliveryMetricsExportToBigQuery(boolean enabled) {}
    public boolean isNotificationDelegationEnabled() { return false; }
    public Task setNotificationDelegationEnabled(boolean enabled) {
        return enabled ? offline() : Tasks.forResult(null);
    }
    private Task offline() { return Tasks.forException(new IOException("Push unavailable offline")); }
    public Task getToken() { return offline(); }
    public Task deleteToken() { return offline(); }
    public Task subscribeToTopic(String topic) { return offline(); }
    public Task unsubscribeFromTopic(String topic) { return offline(); }
    public void send(RemoteMessage message) { throw new IllegalStateException("Push disabled"); }
}
