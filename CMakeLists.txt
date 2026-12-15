cmake_minimum_required(VERSION 3.20)

# Options for building shareable releases (see tools/package.sh)
option(PYX_BUNDLE "macOS: build .app bundles with the discs inside" OFF)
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

# raylib is built from source and linked statically, so launchers need nothing installed to run.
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

# Minimal shared PYX engine runtime (used by all 5 independent launchers)
add_library(pyx_core STATIC
  src/renderer.cpp
  src/script.cpp
  src/ui.cpp
  src/map.cpp
  src/shapes.cpp
  src/model.cpp
  src/audio.cpp
  src/sound.cpp
  src/particles.cpp
  src/physics.cpp
  src/ground.cpp
  src/profile.cpp
  src/launcher_common.cpp
)
target_include_directories(pyx_core PUBLIC src)
target_link_libraries(pyx_core PUBLIC raylib pocketpy)
if(PYX_DEV_DISCS)
  target_compile_definitions(pyx_core PUBLIC PYX_DEV_DISCS="${PYX_DEV_DISCS}")
endif()

function(pyx_add_launcher TARGET_NAME OUT_NAME)
  set(SRCS ${ARGN})
  if(APPLE AND PYX_BUNDLE)
    set(PYX_ICON ${CMAKE_SOURCE_DIR}/assets/PYX.icns)
    set_source_files_properties(${PYX_ICON} PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
    add_executable(${TARGET_NAME} MACOSX_BUNDLE ${SRCS} ${PYX_ICON})
    set_target_properties(${TARGET_NAME} PROPERTIES
      MACOSX_BUNDLE_ICON_FILE PYX.icns
      OUTPUT_NAME ${OUT_NAME}
      MACOSX_BUNDLE_BUNDLE_NAME ${OUT_NAME}
      MACOSX_BUNDLE_GUI_IDENTIFIER io.pyx.${TARGET_NAME}
      MACOSX_BUNDLE_SHORT_VERSION_STRING 0.1
      MACOSX_BUNDLE_BUNDLE_VERSION 0.1)
    add_custom_command(TARGET ${TARGET_NAME} POST_BUILD
      COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_SOURCE_DIR}/discs
              $<TARGET_BUNDLE_CONTENT_DIR:${TARGET_NAME}>/Resources/discs)
  elseif(WIN32)
    add_executable(${TARGET_NAME} WIN32 ${SRCS} src/pyx.rc)
    set_target_properties(${TARGET_NAME} PROPERTIES OUTPUT_NAME ${OUT_NAME})
    target_link_options(${TARGET_NAME} PRIVATE -static -static-libgcc -static-libstdc++ -s)
  else()
    add_executable(${TARGET_NAME} ${SRCS})
    set_target_properties(${TARGET_NAME} PROPERTIES OUTPUT_NAME ${OUT_NAME})
  endif()
  target_link_libraries(${TARGET_NAME} PRIVATE pyx_core)
endfunction()

# 1. CD Case standalone (CD wallet + jewel-case rack + boot/splash)
pyx_add_launcher(pyx_case PYX_Case
  src/main_case.cpp
  src/disc_case.cpp
  src/disc_meta.cpp
  src/boot.cpp
  src/splash.cpp
)

# 2. Loon Game standalone (core engine only)
pyx_add_launcher(loongame LoonGame
  src/main_loongame.cpp
)

# 3. Wall of Games standalone (Hub 2.0 CD changer + PSX/CRT zoom + splash)
pyx_add_launcher(pyx_wall PYX_Wall
  src/main_wall.cpp
  src/hub2.cpp
  src/disc_meta.cpp
  src/boot.cpp
  src/splash.cpp
)

# 4. Editor standalone (6-tab editor + .pyxdisc import/export)
pyx_add_launcher(pyx_editor PYX_Editor
  src/main_editor.cpp
  src/code_editor.cpp
  src/map_editor.cpp
  src/model_editor.cpp
  src/sound_editor.cpp
  src/paint_editor.cpp
  src/fx_editor.cpp
  src/widgets.cpp
  src/discfile.cpp
)

# 5. Computer Minigame Gauntlet standalone (HighScorePC)
pyx_add_launcher(pyx_pc PYX_PC
  src/main_pc.cpp
  src/highscore_pc.cpp
  src/disc_meta.cpp
)
