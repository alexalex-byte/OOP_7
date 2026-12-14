#include <pch.h>
#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <set>
#include <cmath>
#include <algorithm>
#include <limits>
#include <memory>   

enum ErrorCode {
    OK = 0,
    ERR_EXISTS = 1,  //контакт с таким номером уже есть
    ERR_IN_HOLE = 2,  //контакт попадает в отверстие
    ERR_NOT_FOUND = 3,  //контакт не найден
    ERR_INVALID = 4,  //некорректный параметр
    ERR_TYPE = 5,  //контакт другого типа
    ERR_EMPTY = 6   //нет данных
};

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
    double distanceTo(const BoardElement& o) const {
        return distanceTo(o.getX(), o.getY());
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
    int getLayer()  const { return layer_; }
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
    DataContact& operator+=(DataContact& o) { connect(o); return *this; }
    DataContact& operator-=(DataContact& o) { disconnect(o); return *this; }
};

class PowerContact : public Contact {
private:
    double voltage_;
    std::vector<int> connected_numbers_;
public:
    PowerContact(int num, int layer, double x, double y, double v)
        : Contact(num, layer, x, y), voltage_(v) {
    }
    std::string getType() const override { return "Power"; }
    double getVoltage() const { return voltage_; }
    const std::vector<int>& getConnectedNumbers() const { return connected_numbers_; }
    void connect(PowerContact& o) {
        if (this == &o) return;
        if (std::find(connected_numbers_.begin(), connected_numbers_.end(), o.getNumber()) == connected_numbers_.end())
            connected_numbers_.push_back(o.getNumber());
        if (std::find(o.connected_numbers_.begin(), o.connected_numbers_.end(), getNumber()) == o.connected_numbers_.end())
            o.connected_numbers_.push_back(getNumber());
    }
    void disconnect(PowerContact& o) {
        connected_numbers_.erase(std::remove(connected_numbers_.begin(), connected_numbers_.end(), o.getNumber()), connected_numbers_.end());
        o.connected_numbers_.erase(std::remove(o.connected_numbers_.begin(), o.connected_numbers_.end(), getNumber()), o.connected_numbers_.end());
    }
    PowerContact& operator+=(PowerContact& o) { connect(o); return *this; }
    PowerContact& operator-=(PowerContact& o) { disconnect(o); return *this; }
};

class MountingHole : public BoardElement {
private:
    int number_;
    double diameter_;
public:
    MountingHole(int num, double x, double y, double d)
        : BoardElement(x, y), number_(num), diameter_(d) {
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
    std::vector<std::weak_ptr<DataContact>>  data_contacts_;
    std::vector<std::weak_ptr<PowerContact>> power_contacts_;
public:
    Device() = default;
    explicit Device(const std::string& n) : name_(n) {}
    const std::string& getName() const { return name_; }

    void addDataContact(std::shared_ptr<DataContact> c) {
        if (c) data_contacts_.push_back(c);
    }
    void addPowerContact(std::shared_ptr<PowerContact> c) {
        if (c) power_contacts_.push_back(c);
    }

    std::set<double> getVoltages() const {
        std::set<double> vols;
        for (const auto& wp : power_contacts_) {
            if (auto sp = wp.lock()) vols.insert(sp->getVoltage());
        }
        return vols;
    }
};

class Board {
private:
    std::map<int, std::shared_ptr<Contact>> all_contacts_;
    std::vector<MountingHole> holes_;
    std::map<std::string, Device> devices_;

    std::string last_error_;

    void setError(ErrorCode code, const std::string& msg) {
        last_error_ = "[" + std::to_string(code) + "] " + msg;
    }
    void clearError() { last_error_.clear(); }

    void dfs(const std::string& name, std::set<std::string>& visited, std::set<std::string>& comp) const {
        visited.insert(name); comp.insert(name);
        const Device& dev = devices_.at(name);
        for (const auto& wp : dev.getDataContactsWeak()) {
            auto dc = wp.lock(); if (!dc) continue;
            for (int cn : dc->getConnectedNumbers()) {
                for (const auto& p : devices_) {
                    if (p.first == name || visited.count(p.first)) continue;
                    for (const auto& wp2 : p.second.getDataContactsWeak()) {
                        auto o = wp2.lock();
                        if (o && o->getNumber() == cn) { dfs(p.first, visited, comp); break; }
                    }
                }
            }
        }
    }
    bool isInsideAnyHole(double x, double y) const {
        for (const auto& h : holes_) if (h.isInside(x, y)) return true;
        return false;
    }

public:
    Board() = default;
    Board(const Board&) = delete;
    Board& operator=(const Board&) = delete;

    const std::vector<std::weak_ptr<DataContact>>& getDataContactsWeak() const {
        static std::vector<std::weak_ptr<DataContact>> empty; return empty;
    }

    int addDataContact(int num, int layer, double x, double y, const std::string& dev) {
        clearError();
        if (num < 0) { setError(ERR_INVALID, "Negative contact number"); return ERR_INVALID; }
        if (all_contacts_.count(num)) {
            setError(ERR_EXISTS, "Data contact #" + std::to_string(num) + " already exists");
            return ERR_EXISTS;
        }
        if (isInsideAnyHole(x, y)) {
            setError(ERR_IN_HOLE, "Contact #" + std::to_string(num) + " is inside a mounting hole");
            return ERR_IN_HOLE;
        }
        auto c = std::make_shared<DataContact>(num, layer, x, y, dev);
        all_contacts_[num] = c;
        if (devices_.find(dev) == devices_.end())
            devices_.insert(std::make_pair(dev, Device(dev)));
        devices_.at(dev).addDataContact(c);
        return OK;
    }

    int addPowerContact(int num, int layer, double x, double y, double voltage) {
        clearError();
        if (voltage <= 0) { setError(ERR_INVALID, "Voltage must be positive"); return ERR_INVALID; }
        if (all_contacts_.count(num)) {
            setError(ERR_EXISTS, "Power contact #" + std::to_string(num) + " already exists");
            return ERR_EXISTS;
        }
        if (isInsideAnyHole(x, y)) {
            setError(ERR_IN_HOLE, "Power contact #" + std::to_string(num) + " is inside a hole");
            return ERR_IN_HOLE;
        }
        auto c = std::make_shared<PowerContact>(num, layer, x, y, voltage);
        all_contacts_[num] = c;
        return OK;
    }

    int addMountingHole(int num, double x, double y, double diameter) {
        clearError();
        if (diameter <= 0) { setError(ERR_INVALID, "Diameter must be positive"); return ERR_INVALID; }
        holes_.emplace_back(num, x, y, diameter);
        return OK;
    }

    int connectDataContacts(int n1, int n2) {
        clearError();
        auto it1 = all_contacts_.find(n1), it2 = all_contacts_.find(n2);
        if (it1 == all_contacts_.end() || it2 == all_contacts_.end()) {
            setError(ERR_NOT_FOUND, "One of contacts not found"); return ERR_NOT_FOUND;
        }
        auto d1 = std::dynamic_pointer_cast<DataContact>(it1->second);
        auto d2 = std::dynamic_pointer_cast<DataContact>(it2->second);
        if (!d1 || !d2) {
            setError(ERR_TYPE, "Can connect only Data contacts"); return ERR_TYPE;
        }
        *d1 += *d2;
        return OK;
    }
    int disconnectDataContacts(int n1, int n2) {
        clearError();
        auto it1 = all_contacts_.find(n1), it2 = all_contacts_.find(n2);
        if (it1 == all_contacts_.end() || it2 == all_contacts_.end()) {
            setError(ERR_NOT_FOUND, "One of contacts not found"); return ERR_NOT_FOUND;
        }
        auto d1 = std::dynamic_pointer_cast<DataContact>(it1->second);
        auto d2 = std::dynamic_pointer_cast<DataContact>(it2->second);
        if (!d1 || !d2) { setError(ERR_TYPE, "Wrong type"); return ERR_TYPE; }
        *d1 -= *d2;
        return OK;
    }

    int findNearestDataContact(double x, double y) const {
        if (all_contacts_.empty()) return -1;
        int best = -1; double md = std::numeric_limits<double>::infinity();
        for (const auto& p : all_contacts_) {
            if (auto dc = std::dynamic_pointer_cast<DataContact>(p.second)) {
                double d = dc->distanceTo(x, y);
                if (d < md) { md = d; best = dc->getNumber(); }
            }
        }
        return best;
    }
    double findMinDistance() const {
        std::vector<std::shared_ptr<Contact>> v;
        for (const auto& p : all_contacts_) v.push_back(p.second);
        if (v.size() < 2) return 0.0;
        double md = std::numeric_limits<double>::infinity();
        for (size_t i = 0; i < v.size(); ++i)
            for (size_t j = i + 1; j < v.size(); ++j) {
                double d = v[i]->distanceTo(*v[j]);
                if (d < md) md = d;
            }
        return md;
    }

    int getContactsCount() const { return (int)all_contacts_.size(); }
    int getHolesCount() const { return (int)holes_.size(); }
    int getContactCoords(int num, double* x, double* y) const {
        auto it = all_contacts_.find(num);
        if (it == all_contacts_.end()) return 0;
        *x = it->second->getX(); *y = it->second->getY(); return 1;
    }
    const std::string& getLastErrorMessage() const { return last_error_; }
};

extern "C" {
    __declspec(dllexport) void* board_create() { return new Board(); }
    __declspec(dllexport) void board_destroy(void* b) { delete static_cast<Board*>(b); }

    __declspec(dllexport) int board_add_data_contact(void* b, int n, int l, double x, double y, const char* d) {
        return static_cast<Board*>(b)->addDataContact(n, l, x, y, std::string(d));
    }
    __declspec(dllexport) int board_add_power_contact(void* b, int n, int l, double x, double y, double v) {
        return static_cast<Board*>(b)->addPowerContact(n, l, x, y, v);
    }
    __declspec(dllexport) int board_add_mounting_hole(void* b, int n, double x, double y, double d) {
        return static_cast<Board*>(b)->addMountingHole(n, x, y, d);
    }
    __declspec(dllexport) int board_connect(void* b, int n1, int n2) {
        return static_cast<Board*>(b)->connectDataContacts(n1, n2);
    }
    __declspec(dllexport) int board_disconnect(void* b, int n1, int n2) {
        return static_cast<Board*>(b)->disconnectDataContacts(n1, n2);
    }
    __declspec(dllexport) int board_find_nearest(void* b, double x, double y) {
        return static_cast<Board*>(b)->findNearestDataContact(x, y);
    }
    __declspec(dllexport) double board_find_min_distance(void* b) {
        return static_cast<Board*>(b)->findMinDistance();
    }
    __declspec(dllexport) int board_get_contacts_count(void* b) {
        return static_cast<Board*>(b)->getContactsCount();
    }
    __declspec(dllexport) int board_get_holes_count(void* b) {
        return static_cast<Board*>(b)->getHolesCount();
    }
    __declspec(dllexport) int board_get_contact_coords(void* b, int n, double* x, double* y) {
        return static_cast<Board*>(b)->getContactCoords(n, x, y);
    }
    __declspec(dllexport) const char* board_get_last_error(void* b) {
        return static_cast<Board*>(b)->getLastErrorMessage().c_str();
    }
}