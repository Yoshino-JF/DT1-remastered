package com.madfingergames.billing;

/** Unity may still resolve this class by name. No store, receipts or pending requests. */
public final class BillingManager {
    private static void unavailable(UnityCallback cb) {
        if (cb != null) cb.onResult(3, null); // BILLING_UNAVAILABLE
    }
    public static void connect(UnityCallback cb) { unavailable(cb); }
    public static void consumePurchase(String token, UnityCallback cb) { unavailable(cb); }
    public static boolean isGoogleStoreInstalled() { return false; }
    public static void openGoogleStore() {}
    public static void queryProductDetails(String[] ids, String kind, UnityCallback cb) { unavailable(cb); }
    public static void queryPurchases(String kind, UnityCallback cb) { unavailable(cb); }
    public static void requestPurchase(String id, String kind, UnityCallback cb) { unavailable(cb); }
}
