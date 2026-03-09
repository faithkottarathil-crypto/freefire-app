[app]

# (str) Title of your application
title = FreeFire Tournament

# (str) Package name (unique identifier for your app)
package.name = freefiretournament

# (str) Package domain (usually your website or organization)
package.domain = org.freefire.tournament

# (str) Source code where the main.py lives
source.dir = .

# (list) Source files to include (file extensions)
source.include_exts = py,png,jpg,kv,atlas,txt

# (list) List of inclusions using pattern matching
source.include_patterns = assets/*,kv_files/*

# (str) Application versioning
version = 0.1

# (list) Application requirements (Python packages needed)
requirements = python3,kivy==2.1.0,kivymd==1.1.1,sqlite3,hashlib

# (str) Presplash of the application (loading screen)
presplash.filename = %(source.dir)s/assets/splash.png

# (str) Icon of the application (app icon)
icon.filename = %(source.dir)s/assets/icon.png

# (str) Supported orientation (portrait/landscape)
orientation = portrait

# (list) Supported architectures for Android
android.archs = arm64-v8a, armeabi-v7a

# (int) Target Android API (Android version)
android.api = 30

# (int) Minimum Android version your app supports
android.minapi = 21

# (int) Android SDK version
android.sdk = 30

# (str) Android NDK version
android.ndk = 23b

# (bool) Use private data storage
android.private_storage = True

# (list) Android permissions your app needs
android.permissions = INTERNET

# (bool) Make app debuggable (True for testing, False for release)
android.debug = False

# (str) Android logcat filters (for debugging)
#android.logcat_filters = *:S

[buildozer]

# (int) Log level (0-2)
log_level = 2

# (bool) Warn about deprecated options
warn_on_root = 1

# (str) Path to build directory
#build_dir = ./.buildozer

# (str) Path to bin directory (where APK will be created)
#bin_dir = ./bin

# (str) Path to android platform directory
#android_platform = ~/.buildozer/android/platform

[requirements]
# (bool) Automatically accept SDK licenses
android.accept_sdk_license = False