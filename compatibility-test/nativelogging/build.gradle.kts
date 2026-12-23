plugins {
    id("com.android.application")
}

android {
    namespace = "dev.compatibility.nativelogging"
    compileSdk = 36
    ndkVersion = "28.2.13676358"

    defaultConfig {
        applicationId = "dev.compatibility.nativelogging"
        minSdk = 23
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        externalNativeBuild {
            cmake {
                cppFlags += listOf("-O2", "-fvisibility=hidden", "-Wall", "-Wextra")
                arguments += listOf("-DANDROID_STL=c++_static")
            }
        }
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    flavorDimensions += "abi"
    productFlavors {
        create("arm64") {
            dimension = "abi"
            versionNameSuffix = "-arm64"
            ndk { abiFilters += "arm64-v8a" }
        }
        create("x8664") {
            dimension = "abi"
            versionNameSuffix = "-x86_64"
            ndk { abiFilters += "x86_64" }
        }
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
