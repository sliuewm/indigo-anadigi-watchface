// Build config mirrors Google's official WFF "Complications" sample
// (github.com/android/wear-os-samples/tree/main/WatchFaceFormat).
plugins {
    alias(libs.plugins.android.application)
}

android {
    enableKotlin = false
    // Change both IDs if you ever publish this; any unique reverse-domain name works for sideloading.
    namespace = "com.example.indigoanadigi"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.indigoanadigi"
        minSdk = 34 // Wear OS 5 (OnePlus Watch 3 ships on Wear OS 5)
        targetSdk = 37
        versionCode = 2
        versionName = "1.1.0"
    }

    buildTypes {
        debug {
            isMinifyEnabled = true
        }
        release {
            isMinifyEnabled = true
            // Must stay false, or the build can strip the fonts and XML the watch face references.
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
