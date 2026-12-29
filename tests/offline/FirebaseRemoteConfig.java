package com.google.firebase.remoteconfig;

import android.util.Log;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.firebase.FirebaseApp;
import org.retrodroid.offline.LocalValue;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** DT1 Unity bridge. Only defaults supplied by this process are visible. */
public final class FirebaseRemoteConfig implements FirebaseRemoteConfigInfo, ConfigUpdateListenerRegistration {
    private static final FirebaseRemoteConfig LOCAL = new FirebaseRemoteConfig();
    private volatile Map<String,FirebaseRemoteConfigValue> defaults = Collections.emptyMap();
    private volatile FirebaseRemoteConfigSettings settings = new FirebaseRemoteConfigSettings.Builder().build();
    private volatile int status;
    private FirebaseRemoteConfig() { Log.i("DTLocal", "Config defaults only"); }
    public static FirebaseRemoteConfig getInstance() { return LOCAL; }
    public static FirebaseRemoteConfig getInstance(FirebaseApp app) { return LOCAL; }
    public FirebaseRemoteConfigInfo getInfo() { return this; }
    public int getLastFetchStatus() { return status; }
    public long getFetchTimeMillis() { return -1; }
    public FirebaseRemoteConfigSettings getConfigSettings() { return settings; }
    public Task ensureInitialized() { return Tasks.forResult(this); }
    public Task setConfigSettingsAsync(FirebaseRemoteConfigSettings value) {
        settings = value;
        return Tasks.forResult(null);
    }
    public Task setDefaultsAsync(Map<String,?> input) {
        Map<String,FirebaseRemoteConfigValue> next = new HashMap<>();
        for (Map.Entry<String,?> e : input.entrySet()) {
            Object v = e.getValue();
            if (v == null) continue;
            String s = v instanceof byte[] ? new String((byte[])v, StandardCharsets.UTF_8) : v.toString();
            next.put(e.getKey(), new LocalValue(s));
        }
        defaults = Collections.unmodifiableMap(next);
        Log.i("DTLocal", "Default count=" + next.size());
        return Tasks.forResult(null);
    }
    public Task setDefaultsAsync(int resource) {
        return Tasks.forException(new UnsupportedOperationException("Expected Unity defaults map"));
    }
    public Map<String,FirebaseRemoteConfigValue> getAll() { return new HashMap<>(defaults); }
    public Set<String> getKeysByPrefix(String prefix) {
        Set<String> keys = new HashSet<>();
        for (String key : defaults.keySet()) if (prefix == null || key.startsWith(prefix)) keys.add(key);
        return keys;
    }
    public FirebaseRemoteConfigValue getValue(String key) {
        FirebaseRemoteConfigValue value = defaults.get(key);
        return value == null ? new LocalValue(null) : value;
    }
    public String getString(String key) { return getValue(key).asString(); }
    public long getLong(String key) {
        try { return getValue(key).asLong(); } catch (IllegalArgumentException e) { return 0; }
    }
    public double getDouble(String key) {
        try { return getValue(key).asDouble(); } catch (IllegalArgumentException e) { return 0; }
    }
    public boolean getBoolean(String key) {
        try { return getValue(key).asBoolean(); } catch (IllegalArgumentException e) { return false; }
    }
    public Task fetch() {
        status = 1;
        Log.i("DTLocal", "Fetch offline");
        return Tasks.forException(new IOException("No remote config in local mode"));
    }
    public Task fetch(long interval) { return fetch(); }
    public Task fetchAndActivate() { return fetch(); }
    public Task activate() { return Tasks.forResult(Boolean.FALSE); }
    public Task reset() {
        defaults = Collections.emptyMap();
        status = 0;
        settings = new FirebaseRemoteConfigSettings.Builder().build();
        return Tasks.forResult(null);
    }
    public ConfigUpdateListenerRegistration addOnConfigUpdateListener(ConfigUpdateListener listener) { return this; }
    public void remove() {}
}
