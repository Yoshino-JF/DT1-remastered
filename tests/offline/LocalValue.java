package org.retrodroid.offline;

import com.google.firebase.remoteconfig.FirebaseRemoteConfigValue;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Only static (0) and in-app default (1) sources exist in this build. */
public final class LocalValue implements FirebaseRemoteConfigValue {
    private final String value;
    public LocalValue(String value) { this.value = value; }
    public int getSource() { return value == null ? 0 : 1; }
    public String asString() { return value == null ? "" : value; }
    public byte[] asByteArray() { return asString().getBytes(StandardCharsets.UTF_8); }
    public long asLong() { return value == null ? 0 : Long.parseLong(value.trim()); }
    public double asDouble() { return value == null ? 0.0 : Double.parseDouble(value.trim()); }
    public boolean asBoolean() {
        switch (asString().trim().toLowerCase(Locale.ROOT)) {
            case "1": case "true": case "yes": case "y": case "on": case "t": return true;
            case "0": case "false": case "no": case "n": case "off": case "f": case "": return false;
            default: throw new IllegalArgumentException("Not a boolean default");
        }
    }
}
