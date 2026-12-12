// Rumblify ModKit: header-only C++17 Winsock2 UDP client (MIT).
// Link ws2_32.lib (handled automatically on MSVC via #pragma comment).
#pragma once

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif

#include <winsock2.h>
#include <ws2tcpip.h>

#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <locale>
#include <optional>
#include <sstream>
#include <string>
#include <string_view>
#include <utility>

#ifdef _MSC_VER
#pragma comment(lib, "ws2_32.lib")
#endif

namespace rumblify {

inline constexpr std::uint16_t kDefaultPort = 49455;
inline constexpr std::size_t kMaxMessageBytes = 4096;

struct TriggerPick {
    std::string preset;
    std::optional<int> strength; // 0..200 (default 100)
    std::optional<int> start;    // 0..9
    std::optional<int> end;      // 0..9
};

struct TriggerSide {
    enum class Kind { Keep, Off, Pick };
    Kind kind = Kind::Keep;
    TriggerPick pick{};

    static TriggerSide keep() { return {}; }
    static TriggerSide off() { return { Kind::Off, {} }; }
    static TriggerSide set(TriggerPick p) { return { Kind::Pick, std::move(p) }; }
};

inline std::uint16_t discover_udp_port() {
    char* local_app_data = nullptr;
    std::size_t len = 0;
    if (_dupenv_s(&local_app_data, &len, "LOCALAPPDATA") != 0 || !local_app_data) {
        return kDefaultPort;
    }

    std::string path(local_app_data);
    std::free(local_app_data);
    path += "\\Rumblify\\udp_port.txt";

    std::ifstream in(path);
    if (!in.is_open()) {
        return kDefaultPort;
    }

    std::string line;
    if (!std::getline(in, line)) {
        return kDefaultPort;
    }

    // Strip UTF-8 BOM if present.
    if (line.size() >= 3 &&
        static_cast<unsigned char>(line[0]) == 0xEF &&
        static_cast<unsigned char>(line[1]) == 0xBB &&
        static_cast<unsigned char>(line[2]) == 0xBF) {
        line.erase(0, 3);
    }

    char* end_ptr = nullptr;
    unsigned long parsed = std::strtoul(line.c_str(), &end_ptr, 10);
    if (end_ptr == line.c_str() || parsed < 1 || parsed > 65535) {
        return kDefaultPort;
    }
    return static_cast<std::uint16_t>(parsed);
}

inline std::string escape_json(std::string_view input) {
    static constexpr char kHex[] = "0123456789abcdef";
    std::string out;
    out.reserve(input.size() + 8);
    for (unsigned char c : input) {
        switch (c) {
        case '\\': out += "\\\\"; break;
        case '"':  out += "\\\""; break;
        case '\b': out += "\\b"; break;
        case '\f': out += "\\f"; break;
        case '\n': out += "\\n"; break;
        case '\r': out += "\\r"; break;
        case '\t': out += "\\t"; break;
        default:
            if (c < 0x20) {
                out += "\\u00";
                out += kHex[(c >> 4) & 0xF];
                out += kHex[c & 0xF];
            } else {
                out += static_cast<char>(c);
            }
            break;
        }
    }
    return out;
}

class Client {
public:
    explicit Client(std::string game_id, std::optional<std::uint16_t> port = std::nullopt)
        : game_(std::move(game_id)),
          port_(port.value_or(discover_udp_port())) {
        WSADATA wsa{};
        wsa_started_ = (WSAStartup(MAKEWORD(2, 2), &wsa) == 0);
        if (wsa_started_) {
            sock_ = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
            if (sock_ != INVALID_SOCKET) {
                u_long non_blocking = 1;
                ioctlsocket(sock_, FIONBIO, &non_blocking);
            }
        }
        addr_.sin_family = AF_INET;
        addr_.sin_port = htons(port_);
        inet_pton(AF_INET, "127.0.0.1", &addr_.sin_addr);
    }

    ~Client() { close_handles(); }

    Client(const Client&) = delete;
    Client& operator=(const Client&) = delete;

    // Movable, so a Client fits in a std::vector or comes back from a factory. The socket and the
    // WSAStartup reference move with it; a moved-from Client sends nothing (every send returns false).
    Client(Client&& other) noexcept
        : game_(std::move(other.game_)),
          mod_(std::move(other.mod_)),
          port_(other.port_),
          seq_(other.seq_),
          wsa_started_(std::exchange(other.wsa_started_, false)),
          sock_(std::exchange(other.sock_, INVALID_SOCKET)),
          addr_(other.addr_) {}

    Client& operator=(Client&& other) noexcept {
        if (this != &other) {
            close_handles();
            game_ = std::move(other.game_);
            mod_ = std::move(other.mod_);
            port_ = other.port_;
            seq_ = other.seq_;
            wsa_started_ = std::exchange(other.wsa_started_, false);
            sock_ = std::exchange(other.sock_, INVALID_SOCKET);
            addr_ = other.addr_;
        }
        return *this;
    }

    void refresh_port() {
        port_ = discover_udp_port();
        addr_.sin_port = htons(port_);
    }

    bool send_hello(std::string_view mod_name, std::string_view version) {
        std::ostringstream os;
        write_header(os, "hello");
        os << ",\"mod\":\"" << escape_json(mod_name)
           << "\",\"version\":\"" << escape_json(version) << "\"}";
        if (!send_raw(os.str())) return false;
        mod_.assign(mod_name);
        return true;
    }

    bool send_state(
        std::string_view weapon_type,
        std::optional<int> ammo = std::nullopt,
        std::optional<int> ammo_max = std::nullopt,
        std::optional<bool> is_aiming = std::nullopt,
        std::string_view weapon_id = {}) {
        std::ostringstream os;
        write_header(os, "state");
        if (!weapon_id.empty()) {
            os << ",\"weapon_id\":\"" << escape_json(weapon_id) << "\"";
        }
        if (!weapon_type.empty()) {
            os << ",\"weapon_type\":\"" << escape_json(weapon_type) << "\"";
        }
        if (ammo) os << ",\"ammo\":" << *ammo;
        if (ammo_max.has_value()) {
            os << ",\"ammo_max\":" << *ammo_max;
        }
        if (is_aiming.has_value()) {
            os << ",\"is_aiming\":" << (*is_aiming ? "true" : "false");
        }
        os << "}";
        return send_raw(os.str());
    }

    bool send_event(
        std::string_view event_name,
        std::optional<int> ammo = std::nullopt,
        std::string_view weapon_type = {},
        std::string_view weapon_id = {}) {
        std::ostringstream os;
        write_header(os, "event");
        os << ",\"event\":\"" << escape_json(event_name) << "\"";
        if (!weapon_id.empty()) {
            os << ",\"weapon_id\":\"" << escape_json(weapon_id) << "\"";
        }
        if (!weapon_type.empty()) {
            os << ",\"weapon_type\":\"" << escape_json(weapon_type) << "\"";
        }
        if (ammo.has_value()) {
            os << ",\"ammo\":" << *ammo;
        }
        os << "}";
        return send_raw(os.str());
    }

    bool send_recipe(std::string_view recipe, std::optional<int> duration_ms = std::nullopt) {
        std::ostringstream os;
        write_header(os, "effect");
        os << ",\"recipe\":\"" << escape_json(recipe) << "\"";
        if (duration_ms.has_value()) {
            os << ",\"duration_ms\":" << *duration_ms;
        }
        os << "}";
        return send_raw(os.str());
    }

    bool send_effect(
        const TriggerSide& left,
        const TriggerSide& right,
        std::optional<int> duration_ms = std::nullopt) {
        if (left.kind == TriggerSide::Kind::Keep && right.kind == TriggerSide::Kind::Keep) {
            return false;
        }
        std::ostringstream os;
        write_header(os, "effect");
        write_side(os, "left", left);
        write_side(os, "right", right);
        if (duration_ms.has_value()) {
            os << ",\"duration_ms\":" << *duration_ms;
        }
        os << "}";
        return send_raw(os.str());
    }

    bool play(std::string_view cue, double intensity = 1.0, std::string_view side = "both") {
        return cue == "footstep" && (side == "left" || side == "right" || side == "both")
            && send_haptic("play", cue, intensity, side);
    }

    bool set(std::string_view cue, double intensity) {
        return cue == "rain" && send_haptic("set", cue, intensity);
    }

    bool stop(std::string_view cue) {
        return cue == "rain" && send_haptic("stop", cue, std::nullopt);
    }

    bool send_castoff() { return send_event("castoff"); }

    bool send_off() {
        std::ostringstream os;
        write_header(os, "off");
        os << "}";
        return send_raw(os.str());
    }

private:
    bool send_haptic(std::string_view action, std::string_view cue, std::optional<double> intensity,
                     std::string_view side = {}) {
        if (mod_.size() > 64 || mod_.find_first_not_of(" \t\r\n\v\f") == std::string::npos)
            return false;
        if (intensity && !(*intensity >= 0 && *intensity <= 1))
            return false;
        std::ostringstream os;
        os.imbue(std::locale::classic());
        write_header(os, "haptic");
        os << ",\"mod\":\"" << escape_json(mod_) << "\",\"action\":\"" << action << "\",\"cue\":\"" << cue << "\"";
        if (intensity) os << ",\"intensity\":" << *intensity;
        if (!side.empty()) os << ",\"side\":\"" << side << "\"";
        os << "}";
        return send_raw(os.str());
    }

    void close_handles() noexcept {
        if (sock_ != INVALID_SOCKET) {
            closesocket(sock_);
            sock_ = INVALID_SOCKET;
        }
        if (wsa_started_) {
            WSACleanup();
            wsa_started_ = false;
        }
    }

    void write_header(std::ostringstream& os, std::string_view pkt) {
        os << "{\"protocol\":\"rumblify.modapi\",\"rumblify\":1,\"pkt\":\""
           << escape_json(pkt) << "\",\"game\":\"" << escape_json(game_)
           << "\",\"seq\":" << seq_++;
    }

    static void write_side(std::ostringstream& os, const char* name, const TriggerSide& side) {
        if (side.kind == TriggerSide::Kind::Keep) {
            return;
        }
        os << ",\"" << name << "\":";
        if (side.kind == TriggerSide::Kind::Off) {
            os << "null";
            return;
        }
        os << "{\"preset\":\"" << escape_json(side.pick.preset) << "\"";
        if (side.pick.strength.has_value()) os << ",\"strength\":" << *side.pick.strength;
        if (side.pick.start.has_value()) os << ",\"start\":" << *side.pick.start;
        if (side.pick.end.has_value()) os << ",\"end\":" << *side.pick.end;
        os << "}";
    }

    bool send_raw(const std::string& json) {
        if (sock_ == INVALID_SOCKET || json.empty() || json.size() > kMaxMessageBytes) {
            return false;
        }
        int sent = sendto(
            sock_,
            json.data(),
            static_cast<int>(json.size()),
            0,
            reinterpret_cast<const sockaddr*>(&addr_),
            sizeof(addr_));
        return sent == static_cast<int>(json.size());
    }

    std::string game_;
    std::string mod_;
    std::uint16_t port_ = kDefaultPort;
    std::uint32_t seq_ = 0;
    bool wsa_started_ = false;
    SOCKET sock_ = INVALID_SOCKET;
    sockaddr_in addr_{};
};

} // namespace rumblify
