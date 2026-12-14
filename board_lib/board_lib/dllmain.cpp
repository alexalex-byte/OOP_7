#include "pch.h"   
#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <set>
#include <cmath>
#include <algorithm>
#include <limits>

class BoardElement {
private:
    double x_, y_;
public:
    BoardElement(double x, double y) : x_(x), y_(y) {}
    virtual ~BoardElement() = default;
    double getX() const { return x_; }
    double getY() const { return y_; }
    double distanceTo(double px, double py) const {
        return std::sqrt((x_ - px) * (x_ - px) + (y_ - py) * (y_ - py));
    }
    double distanceTo(const BoardElement& other) const {
        return distanceTo(other.getX(), other.getY());
    }
};

class Contact : public BoardElement {
private:
    int number_, layer_;
public:
    Contact(int num, int layer, double x, double y)
        : BoardElement(x, y), number_(num), layer_(layer) {
    }
    virtual ~Contact() = default;
    int getNumber() const { return number_; }
    int getLayer() const { return layer_; }
    virtual std::string getType() const = 0;
};

class DataContact : public Contact {
private:
    std::string device_name_;
    std::vector<int> connected_numbers_;
public:
    DataContact(int num, int layer, double x, double y, const std::string& dev)
        : Contact(num, layer, x, y), device_name_(dev) {
    }
    std::string getType() const override { return "Data"; }
    const std::string& getDeviceName() const { return device_name_; }
    const std::vector<int>& getConnectedNumbers() const { return connected_numbers_; }

    void connect(DataContact& other) {
        if (this == &other) return;
        if (std::find(connected_numbers_.begin(), connected_numbers_.end(), other.getNumber()) == connected_numbers_.end())
            connected_numbers_.push_back(other.getNumber());
        if (std::find(other.connected_numbers_.begin(), other.connected_numbers_.end(), getNumber()) == other.connected_numbers_.end())
            other.connected_numbers_.push_back(getNumber());
    }

    void disconnect(DataContact& other) {
        connected_numbers_.erase(std::remove(connected_numbers_.begin(), connected_numbers_.end(), other.getNumber()), connected_numbers_.end());
        other.connected_numbers_.erase(std::remove(other.connected_numbers_.begin(), other.connected_numbers_.end(), getNumber()), other.connected_numbers_.end());
    }
};

class PowerContact : public Contact {
private:
    double voltage_;
    std::vector<int> connected_numbers_;
public:
    PowerContact(int num, int layer, double x, double y, double voltage)
        : Contact(num, layer, x, y), voltage_(voltage) {
    }
    std::string getType() const override { return "Power"; }
    double getVoltage() const { return voltage_; }
    const std::vector<int>& getConnectedNumbers() const { return connected_numbers_; }

    void connect(PowerContact& other) {
        if (this == &other) return;
        if (std::find(connected_numbers_.begin(), connected_numbers_.end(), other.getNumber()) == connected_numbers_.end())
            connected_numbers_.push_back(other.getNumber());
        if (std::find(other.connected_numbers_.begin(), other.connected_numbers_.end(), getNumber()) == other.connected_numbers_.end())
            other.connected_numbers_.push_back(getNumber());
    }

    void disconnect(PowerContact& other) {
        connected_numbers_.erase(std::remove(connected_numbers_.begin(), connected_numbers_.end(), other.getNumber()), connected_numbers_.end());
        other.connected_numbers_.erase(std::remove(other.connected_numbers_.begin(), other.connected_numbers_.end(), getNumber()), other.connected_numbers_.end());
    }
};

class MountingHole : public BoardElement {
private:
    int number_;
    double diameter_;
public:
    MountingHole(int num, double x, double y, double diameter)
        : BoardElement(x, y), number_(num), diameter_(diameter) {
    }
    int getNumber() const { return number_; }
    double getDiameter() const { return diameter_; }
    bool isInside(double px, double py) const {
        return distanceTo(px, py) <= (diameter_ / 2.0);
    }
};

class Device {
private:
    std::string name_;
    std::vector<DataContact*> data_contacts_;
    std::vector<PowerContact*> power_contacts_;
public:
    Device() = default;
    explicit Device(const std::string& name) : name_(name) {}
    const std::string& getName() const { return name_; }
    void addDataContact(DataContact* c) { if (c) data_contacts_.push_back(c); }
    void addPowerContact(PowerContact* c) { if (c) power_contacts_.push_back(c); }
    const std::vector<DataContact*>& getDataContacts() const { return data_contacts_; }
    const std::vector<PowerContact*>& getPowerContacts() const { return power_contacts_; }
    std::set<double> getVoltages() const {
        std::set<double> vols;
        for (const auto* pc : power_contacts_) vols.insert(pc->getVoltage());
        return vols;
    }
};


class Board {
private:
    std::map<int, Contact*> all_contacts_;
    std::vector<MountingHole> holes_;
    std::map<std::string, Device> devices_;

    void dfs(const std::string& name, std::set<std::string>& visited, std::set<std::string>& component) const {
        visited.insert(name);
        component.insert(name);
        const Device& dev = devices_.at(name);
        for (const DataContact* dc : dev.getDataContacts()) {
            for (int conn_num : dc->getConnectedNumbers()) {
                for (const auto& pair : devices_) {
                    if (pair.first == name) continue;
                    if (visited.count(pair.first)) continue;
                    for (const DataContact* other : pair.second.getDataContacts()) {
                        if (other->getNumber() == conn_num) {
                            dfs(pair.first, visited, component);
                            break;
                        }
                    }
                }
            }
        }
    }

    bool isInsideAnyHole(double x, double y) const {
        for (const auto& hole : holes_) {
            if (hole.isInside(x, y)) return true;
        }
        return false;
    }

public:
    Board() = default;
    ~Board() {
        for (auto& p : all_contacts_) delete p.second;
    }

    Board(const Board&) = delete;
    Board& operator=(const Board&) = delete;

    bool addDataContact(int num, int layer, double x, double y, const std::string& dev) {
        if (all_contacts_.count(num)) return false;
        if (isInsideAnyHole(x, y)) return false;
        DataContact* c = new DataContact(num, layer, x, y, dev);
        all_contacts_[num] = c;
        if (devices_.find(dev) == devices_.end())
            devices_.insert(std::make_pair(dev, Device(dev)));
        devices_.at(dev).addDataContact(c);
        return true;
    }

    bool addPowerContact(int num, int layer, double x, double y, double voltage) {
        if (all_contacts_.count(num)) return false;
        if (isInsideAnyHole(x, y)) return false;
        PowerContact* c = new PowerContact(num, layer, x, y, voltage);
        all_contacts_[num] = c;
        return true;
    }

    bool addMountingHole(int num, double x, double y, double diameter) {
        if (diameter <= 0) return false;
        holes_.emplace_back(num, x, y, diameter);
        return true;
    }

    DataContact* findDataContactByNumber(int num) {
        auto it = all_contacts_.find(num);
        if (it == all_contacts_.end()) return nullptr;
        return dynamic_cast<DataContact*>(it->second);
    }

    PowerContact* findPowerContactByNumber(int num) {
        auto it = all_contacts_.find(num);
        if (it == all_contacts_.end()) return nullptr;
        return dynamic_cast<PowerContact*>(it->second);
    }

    int findNearestDataContact(double x, double y) const {
        if (all_contacts_.empty()) return -1;
        DataContact* nearest = nullptr;
        double min_dist = std::numeric_limits<double>::infinity();
        for (const auto& pair : all_contacts_) {
            if (DataContact* dc = dynamic_cast<DataContact*>(pair.second)) {
                double d = dc->distanceTo(x, y);
                if (d < min_dist) { min_dist = d; nearest = dc; }
            }
        }
        return nearest ? nearest->getNumber() : -1;
    }

    double findMinDistance() const {
        if (all_contacts_.size() < 2) return 0.0;
        double min_dist = std::numeric_limits<double>::infinity();
        auto it1 = all_contacts_.begin();
        while (it1 != all_contacts_.end()) {
            auto it2 = std::next(it1);
            while (it2 != all_contacts_.end()) {
                double d = it1->second->distanceTo(*it2->second);
                if (d < min_dist) min_dist = d;
                ++it2;
            }
            ++it1;
        }
        return min_dist;
    }

    std::vector<std::set<std::string>> findDisconnectedSets() const {
        std::set<std::string> visited;
        std::vector<std::set<std::string>> result;
        for (const auto& pair : devices_) {
            if (visited.find(pair.first) == visited.end()) {
                std::set<std::string> component;
                dfs(pair.first, visited, component);
                result.push_back(component);
            }
        }
        return result;
    }

    bool connectDataContacts(int num1, int num2) {
        DataContact* c1 = findDataContactByNumber(num1);
        DataContact* c2 = findDataContactByNumber(num2);
        if (!c1 || !c2) return false;
        c1->connect(*c2);
        return true;
    }

    bool disconnectDataContacts(int num1, int num2) {
        DataContact* c1 = findDataContactByNumber(num1);
        DataContact* c2 = findDataContactByNumber(num2);
        if (!c1 || !c2) return false;
        c1->disconnect(*c2);
        return true;
    }

    const std::map<int, Contact*>& getAllContacts() const { return all_contacts_; }
    const std::vector<MountingHole>& getHoles() const { return holes_; }
    const std::map<std::string, Device>& getDevices() const { return devices_; }
};


extern "C" {

    __declspec(dllexport) void* board_create() {
        return new Board();
    }

    __declspec(dllexport) void board_destroy(void* board_ptr) {
        delete static_cast<Board*>(board_ptr);
    }

    __declspec(dllexport) int board_add_data_contact(void* board_ptr, int num, int layer, double x, double y, const char* dev) {
        return static_cast<Board*>(board_ptr)->addDataContact(num, layer, x, y, std::string(dev)) ? 1 : 0;
    }

    __declspec(dllexport) int board_add_power_contact(void* board_ptr, int num, int layer, double x, double y, double voltage) {
        return static_cast<Board*>(board_ptr)->addPowerContact(num, layer, x, y, voltage) ? 1 : 0;
    }

    __declspec(dllexport) int board_add_mounting_hole(void* board_ptr, int num, double x, double y, double diameter) {
        return static_cast<Board*>(board_ptr)->addMountingHole(num, x, y, diameter) ? 1 : 0;
    }

 
    __declspec(dllexport) int board_find_nearest(void* board_ptr, double x, double y) {
        return static_cast<Board*>(board_ptr)->findNearestDataContact(x, y);
    }

    __declspec(dllexport) double board_find_min_distance(void* board_ptr) {
        return static_cast<Board*>(board_ptr)->findMinDistance();
    }

  
    __declspec(dllexport) int board_connect_contacts(void* board_ptr, int num1, int num2) {
        return static_cast<Board*>(board_ptr)->connectDataContacts(num1, num2) ? 1 : 0;
    }

    __declspec(dllexport) int board_disconnect_contacts(void* board_ptr, int num1, int num2) {
        return static_cast<Board*>(board_ptr)->disconnectDataContacts(num1, num2) ? 1 : 0;
    }


    __declspec(dllexport) const char* board_get_contact_info(void* board_ptr, int num) {
        Board* board = static_cast<Board*>(board_ptr);
        DataContact* dc = board->findDataContactByNumber(num);
        if (dc) {
            static std::string info;
            info = "DataContact #" + std::to_string(dc->getNumber()) +
                " layer=" + std::to_string(dc->getLayer()) +
                " (" + std::to_string(dc->getX()) + ", " + std::to_string(dc->getY()) + ")" +
                " device=" + dc->getDeviceName();
            return info.c_str();
        }
        return nullptr;
    }

    __declspec(dllexport) int board_get_contact_coords(void* board_ptr, int num, double* x, double* y) {
        Board* board = static_cast<Board*>(board_ptr);
        DataContact* dc = board->findDataContactByNumber(num);
        if (dc) {
            *x = dc->getX();
            *y = dc->getY();
            return 1;
        }
        return 0;
    }

    __declspec(dllexport) int board_get_data_contacts_count(void* board_ptr) {
        int count = 0;
        for (const auto& p : static_cast<Board*>(board_ptr)->getAllContacts()) {
            if (dynamic_cast<DataContact*>(p.second)) count++;
        }
        return count;
    }

    __declspec(dllexport) int board_get_power_contacts_count(void* board_ptr) {
        int count = 0;
        for (const auto& p : static_cast<Board*>(board_ptr)->getAllContacts()) {
            if (dynamic_cast<PowerContact*>(p.second)) count++;
        }
        return count;
    }

    __declspec(dllexport) int board_get_holes_count(void* board_ptr) {
        return static_cast<Board*>(board_ptr)->getHoles().size();
    }
}

