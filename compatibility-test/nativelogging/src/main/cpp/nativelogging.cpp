#include <jni.h>
#include <android/log.h>
#include <cstdio>
#include <unistd.h>

namespace {
constexpr const char* kTag = "CompatDiag";

const char* compileArch() {
#if defined(__aarch64__)
    return "arm64-v8a";
#elif defined(__x86_64__)
    return "x86_64";
#elif defined(__arm__)
    return "armeabi-v7a";
#elif defined(__i386__)
    return "x86";
#else
    return "unknown";
#endif
}
}  // namespace

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm, void* /*reserved*/) {
    (void)vm;
    __android_log_print(
        ANDROID_LOG_INFO,
        kTag,
        "[stage=JNI_ONLOAD] libnativelogging.so JNI_OnLoad entered; compileArch=%s pid=%d",
        compileArch(),
        static_cast<int>(getpid())
    );
    __android_log_print(
        ANDROID_LOG_INFO,
        kTag,
        "[stage=JNI_ONLOAD] informational logging during JNI initialization succeeded"
    );
    return JNI_VERSION_1_6;
}

extern "C" JNIEXPORT jstring JNICALL
Java_dev_compatibility_nativelogging_NativeBridge_probe(JNIEnv* env, jobject /*thiz*/) {
    __android_log_print(
        ANDROID_LOG_INFO,
        kTag,
        "[stage=NATIVE_PROBE] probe invoked; compileArch=%s pid=%d",
        compileArch(),
        static_cast<int>(getpid())
    );
    char buffer[160];
    std::snprintf(
        buffer,
        sizeof(buffer),
        "native probe ok; compileArch=%s; pid=%d",
        compileArch(),
        static_cast<int>(getpid())
    );
    return env->NewStringUTF(buffer);
}
