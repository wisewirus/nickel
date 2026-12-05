[app]

# Scan the app sources for Qt modules and QML.
title = nickel
project_dir = src/nickel
input_file = src/nickel/__main__.py
exec_directory = dist
project_file =
icon =

[python]

# pyside6-deploy uses the active interpreter; this value keeps the config portable.
python_path = python
packages = Nuitka==4.1.1
android_packages = buildozer==1.5.0,cython==0.29.33

[qt]

# Empty values are detected per platform when the deployment command runs.
qml_files =
excluded_qml_plugins =
modules =
plugins =

[android]

wheel_pyside =
wheel_shiboken =
plugins =

[nuitka]

macos.permissions =
mode = onefile
# QtPrintSupport handles export. Skip the separate PDF image reader.
# The macOS virtual keyboard plugin requires a framework outside Qt Essentials.
extra_args = --quiet --noinclude-qt-translations --assume-yes-for-downloads
    --include-data-dir=src/nickel/assets=nickel/assets
    --noinclude-dlls=*/imageformats/*qpdf*
    --noinclude-dlls=*/platforminputcontexts/libqtvirtualkeyboardplugin.dylib

[buildozer]

mode = debug
recipe_dir =
jars_dir =
ndk_path =
sdk_path =
local_libs =
arch =
