cmake_minimum_required(VERSION 3.20)

# Options for building shareable releases (see tools/package.sh)
option(PYX_BUNDLE "macOS: build PYX.app with the discs inside" OFF)
option(PYX_UNIVERSAL "macOS: build for both Apple Silicon and Intel" OFF)
# Your own copy of the app (tools/dev-app.sh): open this discs folder instead of Documents/PYX
set(PYX_DEV_DISCS "" CACHE PATH "discs folder the app opens by default (personal builds only)")
if(PYX_UNIVERSAL)
  set(CMAKE_OSX_ARCHITECTURES "arm64;x86_64" CACHE STRING "" FORCE)
endif()
set(CMAKE_OSX_DEPLOYMENT_TARGET "11.0" CACHE STRING "")

project(pyx C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# raylib is built from source and linked statically, so PYX needs nothing installed to run.
include(FetchContent)
set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(BUILD_GAMES OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
FetchContent_Declare(raylib
  URL https://github.com/raysan5/raylib/archive/refs/tags/5.5.tar.gz
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(raylib)

# pocketpy: tiny embeddable Python interpreter (vendored, single file)
add_library(pocketpy STATIC third_party/pocketpy/pocketpy.c)
target_include_directories(pocketpy PUBLIC third_party/pocketpy)
target_compile_options(pocketpy PRIVATE -w)
if(WIN32)
  target_link_libraries(pocketpy PUBLIC ws2_32)  # pocketpy's socket module uses Winsock
endif()

set(PYX_SOURCES
  src/main.cpp
  src/renderer.cpp
  src/script.cpp
  src/ui.cpp
  src/code_editor.cpp
  src/map.cpp
  src/map_editor.cpp
  src/shapes.cpp
  src/model.cpp
  src/widgets.cpp
  src/model_editor.cpp
  src/audio.cpp
  src/sound.cpp
  src/sound_editor.cpp
  src/discfile.cpp
  src/paint_editor.cpp
  src/particles.cpp
  src/fx_editor.cpp
  src/physics.cpp
  src/ground.cpp
  src/disc_meta.cpp
  src/disc_case.cpp
  src/profile.cpp
  src/highscore.cpp
  src/highscore_pc.cpp
  src/hub2.cpp
  src/boot.cpp
  src/splash.cpp
)

if(APPLE AND PYX_BUNDLE)
  # app icon (regenerate with: python3 tools/make_icon.py assets/icon.png, then see tools/package.sh)
  set(PYX_ICON ${CMAKE_SOURCE_DIR}/assets/PYX.icns)
  set_source_files_properties(${PYX_ICON} PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
  add_executable(pyx MACOSX_BUNDLE ${PYX_SOURCES} ${PYX_ICON})
  set_target_properties(pyx PROPERTIES
    MACOSX_BUNDLE_ICON_FILE PYX.icns
    OUTPUT_NAME PYX
    MACOSX_BUNDLE_BUNDLE_NAME PYX
    MACOSX_BUNDLE_GUI_IDENTIFIER io.pyx.engine
    MACOSX_BUNDLE_SHORT_VERSION_STRING 0.1
    MACOSX_BUNDLE_BUNDLE_VERSION 0.1)
  # ship the example discs inside the app (copied to Documents/PYX on first run)
  add_custom_command(TARGET pyx POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_SOURCE_DIR}/discs
            $<TARGET_BUNDLE_CONTENT_DIR:pyx>/Resources/discs)
elseif(WIN32)
  add_executable(pyx WIN32 ${PYX_SOURCES} src/pyx.rc)  # WIN32 = no console window; .rc embeds the icon
  set_target_properties(pyx PROPERTIES OUTPUT_NAME PYX)
  # link the C/C++ runtime statically so PYX.exe needs no extra DLLs
  target_link_options(pyx PRIVATE -static -static-libgcc -static-libstdc++ -s)
else()
  add_executable(pyx ${PYX_SOURCES})
endif()

target_link_libraries(pyx PRIVATE raylib pocketpy)
if(PYX_DEV_DISCS)
  target_compile_definitions(pyx PRIVATE PYX_DEV_DISCS="${PYX_DEV_DISCS}")
endif()
