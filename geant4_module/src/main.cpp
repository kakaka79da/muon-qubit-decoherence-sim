#include "edep_sim.hpp"

#include <iostream>
#include <stdexcept>
#include <string>

namespace {

void print_help() {
    std::cout << "muon_edep_sim options:\n"
              << "  --mode <dummy|geant4>\n"
              << "  --output <path>\n"
              << "  --n-events <int>\n"
              << "  --total-time-s <float>\n"
              << "  --chip-x-mm <float>\n"
              << "  --chip-y-mm <float>\n"
              << "  --package-z-mm <float>\n"
              << "  --mean-edep-keV <float>\n"
              << "  --sigma-edep-keV <float>\n"
              << "  --theta-sigma-deg <float>\n"
              << "  --seed <int>\n";
}

}  // namespace

int main(int argc, char** argv) {
    std::string mode = "dummy";
    std::string output = "geant4_output/edep_events.csv";
    muon_qubit::SimConfig cfg;

    auto need_value = [&](int& i, const std::string& key) -> std::string {
        if (i + 1 >= argc) {
            throw std::runtime_error("Missing value for " + key);
        }
        return argv[++i];
    };

    try {
        for (int i = 1; i < argc; ++i) {
            const std::string arg = argv[i];
            if (arg == "--mode") {
                mode = need_value(i, arg);
            } else if (arg == "--output") {
                output = need_value(i, arg);
            } else if (arg == "--n-events") {
                cfg.n_events = static_cast<std::size_t>(std::stoull(need_value(i, arg)));
            } else if (arg == "--total-time-s") {
                cfg.total_time_s = std::stod(need_value(i, arg));
            } else if (arg == "--chip-x-mm") {
                cfg.chip_x_mm = std::stod(need_value(i, arg));
            } else if (arg == "--chip-y-mm") {
                cfg.chip_y_mm = std::stod(need_value(i, arg));
            } else if (arg == "--package-z-mm") {
                cfg.package_z_mm = std::stod(need_value(i, arg));
            } else if (arg == "--mean-edep-keV") {
                cfg.mean_edep_keV = std::stod(need_value(i, arg));
            } else if (arg == "--sigma-edep-keV") {
                cfg.sigma_edep_keV = std::stod(need_value(i, arg));
            } else if (arg == "--theta-sigma-deg") {
                cfg.theta_sigma_deg = std::stod(need_value(i, arg));
            } else if (arg == "--seed") {
                cfg.seed = static_cast<std::uint64_t>(std::stoull(need_value(i, arg)));
            } else if (arg == "--help") {
                print_help();
                return 0;
            } else {
                throw std::runtime_error("Unknown argument: " + arg);
            }
        }

        std::vector<muon_qubit::EdepEvent> events;
        if (mode == "geant4") {
            events = muon_qubit::generate_geant4_events(cfg);
        } else {
            events = muon_qubit::generate_dummy_events(cfg);
        }

        muon_qubit::write_csv(output, events);
        std::cout << "[ok] mode=" << mode << "\n";
        std::cout << "[ok] generated events=" << events.size() << "\n";
        std::cout << "[ok] csv=" << output << "\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "[error] " << e.what() << "\n";
        return 1;
    }
}
