package com.tapjoy;

import android.app.Activity;
import android.content.Context;
import android.util.Log;
import java.util.Hashtable;

/** Local offerwall endpoint: no sessions, ad inventory, or rewards. */
public final class Tapjoy {
    public static boolean connect(Context context, String key) { return connect(context, key, null, null); }
    public static boolean connect(Context context, String key, Hashtable options) {
        return connect(context,key,options,null);
    }
    public static boolean connect(Context context, String key, Hashtable options, TJConnectListener listener) {
        Log.i("DTLocal", "Offerwall offline");
        if (listener != null) listener.onConnectFailure(1, "Offerwall disabled offline");
        return false;
    }
    public static boolean isConnected() { return false; }
    public static void getCurrencyBalance(TJGetCurrencyBalanceListener listener) {
        Log.i("DTLocal", "Offerwall offline");
        if (listener != null) listener.onGetCurrencyBalanceResponseFailure("Offerwall disabled offline");
    }
    public static void setActivity(Activity activity) {}
    public static void onActivityStart(Activity activity) {}
    public static void onActivityStop(Activity activity) {}
    public static void startSession() {}
    public static void endSession() {}
    public static void setDebugEnabled(boolean enabled) {}
    public static void setLoggingLevel(TJLogLevel level) {}
    public static String getVersion() { return "offline"; }
    public static TJPrivacyPolicy getPrivacyPolicy() { return TJPrivacyPolicy.getInstance(); }
    public static String getUserID() { return null; }
}
