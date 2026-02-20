#include "edep_sim.hpp"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <random>
#include <stdexcept>

#ifdef USE_GEANT4
#include "G4SystemOfUnits.hh"
#endif

namespace muon_qubit {
namespace {

constexpr double kMinEdepKeV = 0.1;

}  // namespace

std::vector<EdepEvent> generate_dummy_events(const SimConfig& cfg) {
    std::mt19937_64 rng(cfg.seed);
    std::uniform_real_distribution<double> u01(0.0, 1.0);
    std::uniform_real_distribution<double> ux(-cfg.chip_x_mm / 2.0, cfg.chip_x_mm / 2.0);
    std::uniform_real_distribution<double> uy(-cfg.chip_y_mm / 2.0, cfg.chip_y_mm / 2.0);
    std::uniform_real_distribution<double> uz(-cfg.package_z_mm / 2.0, cfg.package_z_mm / 2.0);
    std::normal_distribution<double> edep_dist(cfg.mean_edep_keV, cfg.sigma_edep_keV);

    std::vector<EdepEvent> events;
    events.reserve(cfg.n_events);

    for (std::size_t i = 0; i < cfg.n_events; ++i) {
        const double t0 = u01(rng) * cfg.total_time_s;
        const double edep = std::max(kMinEdepKeV, edep_dist(rng));

        events.push_back(EdepEvent{
            i,
            t0,
            ux(rng),
            uy(rng),
            uz(rng),
            edep,
        });
    }

    std::sort(events.begin(), events.end(), [](const EdepEvent& a, const EdepEvent& b) {
        return a.t0_s < b.t0_s;
    });

    for (std::size_t i = 0; i < events.size(); ++i) {
        events[i].event_id = i;
    }

    return events;
}

std::vector<EdepEvent> generate_geant4_events(const SimConfig& cfg) {
#ifdef USE_GEANT4
    // 한국어 메모:
    // 실제 Geant4 민감검출기(SD)에서 Edep를 수집하도록 확장 가능한 자리.
    // 현재 템플릿에서는 빠른 재현성 확보를 위해 dummy 이벤트 생성기를 사용한다.
    return generate_dummy_events(cfg);
#else
    // USE_GEANT4 미활성 시에도 실행 가능하게 graceful fallback.
    return generate_dummy_events(cfg);
#endif
}

void write_csv(const std::string& path, const std::vector<EdepEvent>& events) {
    const std::filesystem::path p(path);
    if (p.has_parent_path()) {
        std::filesystem::create_directories(p.parent_path());
    }

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output file: " + path);
    }

    ofs << "event_id,t0_s,x_mm,y_mm,z_mm,Edep_keV\n";
    ofs << std::setprecision(12);

    for (const auto& e : events) {
        ofs << e.event_id << ',' << e.t0_s << ',' << e.x_mm << ',' << e.y_mm << ',' << e.z_mm << ','
            << e.edep_keV << '\n';
    }
}

}  // namespace muon_qubit
