cmake_minimum_required(VERSION 3.16)

if(NOT DEFINED ENV{IDF_PATH} OR NOT EXISTS "$ENV{IDF_PATH}/tools/cmake/project.cmake")
    message(FATAL_ERROR "Activate an installed ESP-IDF 5.3.x to 5.5.x environment. Reference version is 5.3.2.")
endif()
include("$ENV{IDF_PATH}/tools/cmake/version.cmake")
if(NOT IDF_VERSION_MAJOR EQUAL 5 OR IDF_VERSION_MINOR LESS 3 OR IDF_VERSION_MINOR GREATER 5)
    message(FATAL_ERROR "This integration targets ESP-IDF 5.3.x to 5.5.x. Review API compatibility before changing this guard.")
endif()
if(NOT IDF_VERSION_MINOR EQUAL 3 OR NOT IDF_VERSION_PATCH EQUAL 2)
    message(WARNING "Reference IDF version is 5.3.2. This patch release needs its own build and hardware checks.")
endif()

set(R3_QORVO_COMPONENT_DIR "" CACHE PATH "External licensed QM33120W ESP-IDF component directory")
set(R3_QORVO_COMPONENT "" CACHE STRING "Name of external licensed QM33120W driver component")
if(NOT R3_QORVO_COMPONENT OR NOT EXISTS "${R3_QORVO_COMPONENT_DIR}/CMakeLists.txt")
    message(FATAL_ERROR "Supply R3_QORVO_COMPONENT_DIR and R3_QORVO_COMPONENT for a real licensed QM33120W component including its platform support")
endif()
# Component dependency discovery also runs in a child CMake process.
set(ENV{R3_QORVO_COMPONENT} "${R3_QORVO_COMPONENT}")
set(EXTRA_COMPONENT_DIRS
    "${CMAKE_CURRENT_LIST_DIR}/../firmware/espidf/r3_rx"
    "${CMAKE_CURRENT_LIST_DIR}/../radio"
    "${R3_QORVO_COMPONENT_DIR}"
)
include("$ENV{IDF_PATH}/tools/cmake/project.cmake")
project(r3_anchor_receiver)
