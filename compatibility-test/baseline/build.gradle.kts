plugins {
    id("com.android.application")
}

android {
    namespace = "dev.compatibility.baseline"
    compileSdk = 36

    defaultConfig {
        applicationId = "dev.compatibility.baseline"
        minSdk = 23
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    signingConfigs {
        val storePath = System.getenv("COMPAT_KEYSTORE")
        val storePass = System.getenv("COMPAT_STORE_PASSWORD")
        if (!storePath.isNullOrBlank() && !storePass.isNullOrBlank()) {
            create("compat") {
                storeFile = file(storePath)
                storePassword = storePass
                keyAlias = System.getenv("COMPAT_KEY_ALIAS") ?: "compatdev"
                keyPassword = System.getenv("COMPAT_KEY_PASSWORD") ?: storePass
                enableV1Signing = true
                enableV2Signing = true
                enableV3Signing = true
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("compat")
                ?: throw GradleException("COMPAT_KEYSTORE / COMPAT_STORE_PASSWORD required; run scripts/build-all.sh")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":core"))
}
