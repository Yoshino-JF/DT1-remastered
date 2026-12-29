package com.google.android.ump;

import android.app.Activity;
import android.content.Context;
import android.util.Log;

/** No ad inventory, no tracking or consent decisions, no UMP network requests. */
public final class UserMessagingPlatform implements ConsentInformation {
    private static final UserMessagingPlatform LOCAL = new UserMessagingPlatform();
    public static ConsentInformation getConsentInformation(Context context) { return LOCAL; }
    public boolean canRequestAds() { return false; }
    public int getConsentStatus() { return 0; } // UNKNOWN
    public boolean isConsentFormAvailable() { return false; }
    public PrivacyOptionsRequirementStatus getPrivacyOptionsRequirementStatus() {
        return PrivacyOptionsRequirementStatus.UNKNOWN;
    }
    public void reset() {}
    private static FormError unavailable() { return new FormError(2,"Ads unavailable offline"); }
    public void requestConsentInfoUpdate(Activity activity, ConsentRequestParameters options,
            OnConsentInfoUpdateSuccessListener success, OnConsentInfoUpdateFailureListener failure) {
        Log.i("DTLocal","Ad requests disabled");
        failure.onConsentInfoUpdateFailure(unavailable());
    }
    public static void loadConsentForm(Context context, OnConsentFormLoadSuccessListener success,
                                       OnConsentFormLoadFailureListener failure) {
        failure.onConsentFormLoadFailure(unavailable());
    }
    public static void loadAndShowConsentFormIfRequired(Activity activity,
            ConsentForm.OnConsentFormDismissedListener callback) { callback.onConsentFormDismissed(unavailable()); }
    public static void showPrivacyOptionsForm(Activity activity,
            ConsentForm.OnConsentFormDismissedListener callback) { callback.onConsentFormDismissed(unavailable()); }
    public interface OnConsentFormLoadSuccessListener { void onConsentFormLoadSuccess(ConsentForm form); }
    public interface OnConsentFormLoadFailureListener { void onConsentFormLoadFailure(FormError error); }
}
