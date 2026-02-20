#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace muon_qubit {

struct EdepEvent {
    std::size_t event_id;
    double t0_s;
    double x_mm;
    double y_mm;
    double z_mm;
    double edep_keV;
};

struct SimConfig {
    std::size_t n_events = 600;
    double total_time_s = 0.02;
    double chip_x_mm = 10.0;
    double chip_y_mm = 10.0;
    double package_z_mm = 4.0;
    double mean_edep_keV = 250.0;
    double sigma_edep_keV = 80.0;
    double theta_sigma_deg = 12.0;
    std::uint64_t seed = 2026;
};

std::vector<EdepEvent> generate_dummy_events(const SimConfig& cfg);
std::vector<EdepEvent> generate_geant4_events(const SimConfig& cfg);
void write_csv(const std::string& path, const std::vector<EdepEvent>& events);

}  // namespace muon_qubit
