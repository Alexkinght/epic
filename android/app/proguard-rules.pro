# Keep Kotlinx Serialization generated serializers
-keepattributes *Annotation*, InnerClasses
-dontnote kotlinx.serialization.AnnotationsKt
-keepclassmembers class kotlinx.serialization.json.** {
    *** Companion;
}
-keepclasseswithmembers class kotlinx.serialization.json.** {
    kotlinx.serialization.KSerializer serializer(...);
}
-keep,includedescriptorclasses class com.epicclaimer.android.data.**$$serializer { *; }
-keepclassmembers class com.epicclaimer.android.data.** {
    *** Companion;
}
-keepclasseswithmembers class com.epicclaimer.android.data.** {
    kotlinx.serialization.KSerializer serializer(...);
}
