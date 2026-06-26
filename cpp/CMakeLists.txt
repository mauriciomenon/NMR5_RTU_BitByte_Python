cmake_minimum_required(VERSION 3.21)

if(APPLE)
    set(CMAKE_OSX_DEPLOYMENT_TARGET "26.0" CACHE STRING "macOS deployment target used by CMake" FORCE)
endif()

project(NMR5RTU VERSION 0.2.0 LANGUAGES CXX)

include(GNUInstallDirs)
include(CTest)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

string(TOLOWER "${CMAKE_SYSTEM_PROCESSOR}" NMR5_SYSTEM_PROCESSOR)
if(NMR5_SYSTEM_PROCESSOR MATCHES "^(arm64|aarch64)$")
    set(NMR5_DIST_ARCH "arm64")
elseif(NMR5_SYSTEM_PROCESSOR MATCHES "^(x86_64|amd64)$")
    set(NMR5_DIST_ARCH "amd64")
else()
    set(NMR5_DIST_ARCH "${NMR5_SYSTEM_PROCESSOR}")
endif()

if(APPLE)
    set(NMR5_DIST_OS "macos")
elseif(WIN32)
    set(NMR5_DIST_OS "w11")
else()
    set(NMR5_DIST_OS "debian" CACHE STRING "Linux distribution folder used by package targets")
endif()

find_package(Qt6 REQUIRED COMPONENTS Core Gui Qml Quick QuickControls2)

if(Qt6_VERSION VERSION_GREATER_EQUAL "6.8.0")
    qt_policy(SET QTP0001 NEW)
    qt_policy(SET QTP0004 NEW)
endif()

qt_standard_project_setup()

set_source_files_properties(qml/Theme.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)

add_library(nmr5_calculators STATIC
    src/AnalogCalculator.cpp
    src/AnalogCalculator.h
    src/PointCalculator.cpp
    src/PointCalculator.h
)

target_include_directories(nmr5_calculators
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_link_libraries(nmr5_calculators
    PUBLIC
        Qt6::Core
)

add_library(nmr5_backend STATIC
    src/AppBackend.cpp
    src/AppBackend.h
)

target_link_libraries(nmr5_backend
    PUBLIC
        nmr5_calculators
        Qt6::Core
)

qt_add_executable(nmr5_rtu
    src/main.cpp
    src/TableData.cpp
    src/TableData.h
    src/TableProvider.cpp
    src/TableProvider.h
)

qt_add_resources(nmr5_rtu table_data
    PREFIX "/"
    FILES
        data/rtu_rows.csv
        data/cable_rows.csv
)

qt_add_qml_module(nmr5_rtu
    URI NMR5
    VERSION 1.0
    QML_FILES
        qml/CalcField.qml
        qml/DataPanel.qml
        qml/FieldLabel.qml
        qml/Main.qml
        qml/ResultRow.qml
        qml/ResultValue.qml
        qml/SectionBox.qml
        qml/Theme.qml
)

target_link_libraries(nmr5_rtu
    PRIVATE
        nmr5_backend
        nmr5_calculators
        Qt6::Core
        Qt6::Gui
        Qt6::Qml
        Qt6::Quick
        Qt6::QuickControls2
)

if(APPLE)
    set_property(TARGET nmr5_rtu PROPERTY MACOSX_DEPLOYMENT_TARGET "26.0")
endif()

set_target_properties(nmr5_rtu PROPERTIES OUTPUT_NAME nmr5_rtu)

if(BUILD_TESTING)
    find_package(Qt6 REQUIRED COMPONENTS Test)

    add_executable(nmr5_calculator_tests
        src/TableData.cpp
        src/TableData.h
        src/TableProvider.cpp
        src/TableProvider.h
        tests/calculator_tests.cpp
    )

    target_link_libraries(nmr5_calculator_tests
        PRIVATE
            nmr5_backend
            nmr5_calculators
            Qt6::Gui
            Qt6::Test
    )

    add_test(NAME nmr5_calculator_tests COMMAND nmr5_calculator_tests)
endif()

install(TARGETS nmr5_rtu
    BUNDLE DESTINATION .
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
)

install(DIRECTORY data/
    DESTINATION ${CMAKE_INSTALL_DATADIR}/nmr5-rtu/data
    FILES_MATCHING PATTERN "*.csv"
)

set(CPACK_PACKAGE_NAME "nmr5-rtu")
set(CPACK_PACKAGE_VENDOR "Mauricio Menon")
set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "NMR5 RTU C++20 Qt interface")
set(CPACK_PACKAGE_VERSION ${PROJECT_VERSION})
set(NMR5_DIST_DIR "${CMAKE_CURRENT_SOURCE_DIR}/dist")
set(NMR5_PLATFORM_DIST_DIR "${NMR5_DIST_DIR}/${NMR5_DIST_OS}/${NMR5_DIST_ARCH}")
set(NMR5_PACKAGE_PURE_DIR "${NMR5_PLATFORM_DIST_DIR}/pure")
set(NMR5_PACKAGE_PURE_STAGE_DIR "${NMR5_PLATFORM_DIST_DIR}/pure.stage")
set(CPACK_PACKAGE_DIRECTORY "${NMR5_PACKAGE_PURE_DIR}")
set(CPACK_GENERATOR "TGZ;ZIP")
set(CPACK_DEBIAN_PACKAGE_MAINTAINER "Mauricio Menon")
set(CPACK_DEBIAN_PACKAGE_SECTION "utils")
set(CPACK_DEBIAN_PACKAGE_SHLIBDEPS OFF)

include(CPack)

add_custom_target(package_pure
    COMMAND ${CMAKE_COMMAND} -E rm -rf "${NMR5_PACKAGE_PURE_STAGE_DIR}"
    COMMAND ${CMAKE_COMMAND} -E make_directory "${NMR5_PACKAGE_PURE_STAGE_DIR}"
    COMMAND ${CMAKE_CPACK_COMMAND} --config "${CMAKE_BINARY_DIR}/CPackConfig.cmake" -B "${NMR5_PACKAGE_PURE_STAGE_DIR}"
    COMMAND ${CMAKE_COMMAND} -E rm -rf "${NMR5_PACKAGE_PURE_STAGE_DIR}/_CPack_Packages"
    COMMAND ${CMAKE_COMMAND} -E rm -rf "${NMR5_PACKAGE_PURE_DIR}"
    COMMAND ${CMAKE_COMMAND} -E rename "${NMR5_PACKAGE_PURE_STAGE_DIR}" "${NMR5_PACKAGE_PURE_DIR}"
    DEPENDS nmr5_rtu
    COMMENT "Generating pure package without bundled Qt runtime"
)

if(APPLE)
    add_custom_target(package_with_qt
        COMMAND bash "${CMAKE_CURRENT_SOURCE_DIR}/scripts/package_macos.sh"
            "$<TARGET_FILE:nmr5_rtu>"
            "${NMR5_PLATFORM_DIST_DIR}"
            "${PROJECT_VERSION}"
        COMMAND ${CMAKE_COMMAND} -E rm -f
            "${NMR5_PLATFORM_DIST_DIR}/.DS_Store"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        DEPENDS nmr5_rtu
        COMMENT "Generating macOS package with bundled Qt runtime"
    )
elseif(WIN32)
    add_custom_target(package_with_qt
        COMMAND powershell -ExecutionPolicy Bypass -File
            "${CMAKE_CURRENT_SOURCE_DIR}/scripts/package_w11.ps1"
            -BuildDir "${CMAKE_BINARY_DIR}"
            -InstallDir "${NMR5_PLATFORM_DIST_DIR}/nmr5_rtu"
            -Version "${PROJECT_VERSION}"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        DEPENDS nmr5_rtu
        COMMENT "Generating Windows package with bundled Qt runtime"
    )
elseif(UNIX)
    add_custom_target(package_with_qt
        COMMAND bash "${CMAKE_CURRENT_SOURCE_DIR}/scripts/package_debian.sh"
            "$<TARGET_FILE:nmr5_rtu>"
            "${NMR5_PLATFORM_DIST_DIR}"
            "${PROJECT_VERSION}"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        DEPENDS nmr5_rtu
        COMMENT "Generating Linux package with bundled Qt runtime"
    )
endif()

add_custom_target(package_all
    DEPENDS package_pure package_with_qt
)
