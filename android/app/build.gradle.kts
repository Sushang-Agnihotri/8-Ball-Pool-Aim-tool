import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Release signing is optional: without keystore.properties (never committed) the release APK is unsigned.
val signing = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

android {
    namespace = "io.github.sushangagnihotri.poolaim"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.sushangagnihotri.poolaim"
        minSdk = 24
        targetSdk = 36
        versionCode = 20000
        versionName = "2.0.0"
    }
    signingConfigs {
        if (signing.containsKey("storeFile")) {
            create("release") {
                storeFile = file(signing.getProperty("storeFile"))
                storePassword = signing.getProperty("storePassword")
                keyAlias = signing.getProperty("keyAlias")
                keyPassword = signing.getProperty("keyPassword")
            }
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.findByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
    // Leaves out the encrypted dependency list that only Google Play can read, so the APK stays easy to audit.
    dependenciesInfo {
        includeInApk = false
        includeInBundle = false
    }
    lint { abortOnError = true }
}

// The app itself has no third-party dependencies. JUnit is used for tests only.
dependencies {
    testImplementation("junit:junit:4.13.2")
}
