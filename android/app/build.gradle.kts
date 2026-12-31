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
