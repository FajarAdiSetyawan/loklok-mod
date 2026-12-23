import org.gradle.api.initialization.resolve.RepositoriesMode

pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        maven {
            name = "JCenterAliyunMirror"
            url = uri("https://maven.aliyun.com/repository/jcenter")
            content {
                includeModule("com.tencent", "mmkv-static")
            }
        }
    }
}

rootProject.name = "compatibility-test"
include(":core", ":baseline", ":mmkvlegacy", ":mmkvLatest", ":nativelogging")
