[app]

# AdvAttend Server - Android APK (Bit Dream IT)
# The SAME pure-Python (stdlib-only) hub that ships for Windows/Unix,
# packaged as an Android service app. Build:
#     pip install buildozer cython
#     buildozer android debug        (first run downloads the SDK/NDK)
#     -> bin/AdvAttend-<version>-debug.apk

title = AdvAttend
package.name = advattend
package.domain = com.bitdreamit

source.dir = .
source.include_exts = py,html,ico

version = 2.3.16

# stdlib-only hub + pyjnius (for opening the browser). No Kivy needed -
# the UI is the hub's own console in the phone's browser.
requirements = python3,pyjnius

orientation = portrait
fullscreen = 0
android.archs = arm64-v8a,armeabi-v7a

# permissions: INTERNET for the hub + devices, storage for the database
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,FOREGROUND_SERVICE

# the service_only bootstrap runs main.py as a foreground service - a
# server app with no own GUI (the console opens in the browser)
bootstrap = service_only

# keep the service alive
android.api = 34
android.minapi = 24
android.allow_backup = True

log_level = 2
copy_libs = 0

[buildozer]
log_level = 2
warn_on_root = 1

# debug APK is signed with the auto key; for Play Store:
#   buildozer android release  (needs a real keystore)
