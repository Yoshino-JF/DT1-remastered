import com.google.android.ump.*;

class CallbackCheck {
    static int calls;
    static void error(FormError e) {
        if(e==null || e.getErrorCode()!=2) throw new AssertionError();
        ++calls;
    }
    static void count(int n) {
        if(calls!=n) throw new AssertionError("callback count "+calls);
    }
    public static void main(String[] args) {
        ConsentInformation c=UserMessagingPlatform.getConsentInformation(null);
        ConsentRequestParameters p=new ConsentRequestParameters.Builder()
            .setConsentDebugSettings(new ConsentDebugSettings.Builder(null).build())
            .setTagForUnderAgeOfConsent(true).build();
        if(!p.isTagForUnderAgeOfConsent()) throw new AssertionError();
        c.requestConsentInfoUpdate(null,p,()->{throw new AssertionError();},CallbackCheck::error);
        count(1);
        UserMessagingPlatform.loadConsentForm(null,x->{throw new AssertionError();},CallbackCheck::error);
        count(2);
        UserMessagingPlatform.loadAndShowConsentFormIfRequired(null,CallbackCheck::error);
        count(3);
        UserMessagingPlatform.showPrivacyOptionsForm(null,CallbackCheck::error);
        count(4);
        c.reset();
        if(c.getConsentStatus()!=0 || c.canRequestAds() || c.isConsentFormAvailable() ||
           c.getPrivacyOptionsRequirementStatus()!=ConsentInformation.PrivacyOptionsRequirementStatus.UNKNOWN)
            throw new AssertionError();
        System.out.println("PASS 4 independent failure callbacks, offline state unchanged");
    }
}
