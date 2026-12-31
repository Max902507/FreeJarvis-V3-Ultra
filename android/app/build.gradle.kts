plugins {
    id("com.android.application")
    id("com.chaquo.python")
}
android {
    namespace = "de.freejarvis.android"
    compileSdk = 35
    defaultConfig {
        // Separate package ID avoids update/signature conflicts with older test APKs.
        applicationId = "de.jarvis.v3ultra"
        minSdk = 26
        targetSdk = 32
        versionCode = 2
        versionName = "3.0.2-android"
        ndk { abiFilters += listOf("arm64-v8a") }
    }
}

// Kotlin 1.8+ bundles the JDK 7/8 extensions into kotlin-stdlib.
// Older AndroidX dependencies may still pull the legacy split artifacts,
// which causes duplicate classes during D8 packaging.
configurations.configureEach {
    exclude(group = "org.jetbrains.kotlin", module = "kotlin-stdlib-jdk7")
    exclude(group = "org.jetbrains.kotlin", module = "kotlin-stdlib-jdk8")
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.core:core-ktx:1.15.0")
}
