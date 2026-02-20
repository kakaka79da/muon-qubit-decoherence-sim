cmake_minimum_required(VERSION 3.16)
project(muon_edep_sim LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(USE_GEANT4 "Build with Geant4 linkage" OFF)

add_library(edep_core STATIC src/edep_sim.cpp)
target_include_directories(edep_core PUBLIC include)
target_compile_options(edep_core PRIVATE -Wall -Wextra -Wpedantic)

add_executable(muon_edep_sim src/main.cpp)
target_link_libraries(muon_edep_sim PRIVATE edep_core)

if(USE_GEANT4)
    find_package(Geant4 REQUIRED)
    target_compile_definitions(edep_core PUBLIC USE_GEANT4=1)
    target_include_directories(edep_core PUBLIC ${Geant4_INCLUDE_DIRS})
    target_link_libraries(edep_core PUBLIC ${Geant4_LIBRARIES})
endif()
