plugins {
    id("com.android.application")
    id("com.chaquo.python")
}
android {
    namespace = "de.freejarvis.android"
    compileSdk = 35
    defaultConfig {
        applicationId = "de.freejarvis.android"
        minSdk = 26
        targetSdk = 32
        versionCode = 1
        versionName = "3.0.1-android"
        ndk { abiFilters += listOf("arm64-v8a") }
    }
}
dependencies {
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.core:core-ktx:1.15.0")
}
