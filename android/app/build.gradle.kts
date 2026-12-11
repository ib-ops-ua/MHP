import java.util.Properties

plugins { id("com.android.application") }

val uploadStoreFile = System.getenv("MHP_UPLOAD_KEYSTORE_PATH")
val uploadAlias = System.getenv("MHP_UPLOAD_KEY_ALIAS")
val uploadStorePass = System.getenv("MHP_UPLOAD_STORE_PASSWORD")
val uploadKeyPass = System.getenv("MHP_UPLOAD_KEY_PASSWORD")
val canSign = listOf(uploadStoreFile, uploadAlias, uploadStorePass, uploadKeyPass).all { !it.isNullOrBlank() }

// Single source of the version for every build type (android/version.properties, audit QA-013).
val wowVersion = Properties().also { p -> rootProject.file("version.properties").inputStream().use { p.load(it) } }

android {
    namespace = "ua.mhp.traininggame"
    compileSdk = 36
    defaultConfig {
        applicationId = "ua.mhp.traininggame"
        minSdk = 29 // Android 10: WebView updates ended for Android 5–9 (manager decision 07.12.2026)
        targetSdk = 36
        buildConfigField("boolean", "WEB_DEBUG", "false")
        versionCode = wowVersion.getProperty("versionCode").toInt()
        versionName = wowVersion.getProperty("versionName")
    }
    signingConfigs {
        // CI test builds (debug and qa, installed on emulators) are signed with this one committed key,
        // so every new build installs over the previous one in the upgrade tests (analyst P0,
        // 07.12.2026). This key is public on purpose and is never used for Google Play. Up to build 30
        // tester APKs carried it too; it became public on 10.12.2026 and Play Protect blocked v30, so
        // from build 31 the tester APK is the "pilot" build below (never qa: qa has WebView inspection
        // on), built unsigned and signed outside CI with a private tester key kept outside every
        // repository (docs/release/TESTER_KEY_UA.md). The Play upload key lives only in GitHub secrets.
        create("wowTest") {
            storeFile = file("wow-test.keystore")
            storePassword = "wowtest"
            keyAlias = "wowtest"
            keyPassword = "wowtest"
        }
    }
    if (canSign) {
        signingConfigs {
            create("upload") {
                storeFile = file(uploadStoreFile!!)
                keyAlias = uploadAlias!!
                storePassword = uploadStorePass!!
                keyPassword = uploadKeyPass!!
            }
        }
    }
    buildTypes {
        debug {
            isDebuggable = true
            signingConfig = signingConfigs.getByName("wowTest")
        }
        release {
            isDebuggable = false
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            if (canSign) signingConfig = signingConfigs.getByName("upload")
        }
        // "qa": the release code (minified, resources shrunk, not debuggable) signed with the test
        // key so CI can install it on the emulator and run the learner journey against what Google
        // Play will ship. Only WebView inspection is on, for the test driver. Never uploaded to Play.
        create("qa") {
            initWith(getByName("release"))
            isDebuggable = false
            signingConfig = signingConfigs.getByName("wowTest")
            buildConfigField("boolean", "WEB_DEBUG", "true")
        }
        // "pilot": the APK testers install by hand (AGP forbids build type names starting with "test") (security audit 11.12.2026, P0-02/P0-03). The
        // release code as Google Play ships it: minified, not debuggable, WebView NOT inspectable.
        // CI builds it unsigned; it is signed outside CI with the private tester key and is the
        // only APK that may go into release/vNN/testers. "qa" and "debug" never go to people.
        create("pilot") {
            initWith(getByName("release"))
            isDebuggable = false
            signingConfig = null
            buildConfigField("boolean", "WEB_DEBUG", "false")
        }
    }
    buildFeatures {
        buildConfig = true
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    lint {
        abortOnError = true
        warningsAsErrors = false
        checkReleaseBuilds = true
    }
    dependenciesInfo {
        // The app has no third-party dependencies; skip the (empty) encrypted metadata block.
        // Keeps the APK reproducible and acceptable for F-Droid-style stores.
        includeInApk = false
        includeInBundle = false
    }
    packaging {
        resources.excludes.add("META-INF/*.kotlin_module")
    }
}
