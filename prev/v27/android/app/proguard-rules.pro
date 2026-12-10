# The web app calls these by name through window.MHPAndroid.
-keepclassmembers class ua.mhp.traininggame.MainActivity$Bridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes RuntimeVisibleAnnotations
