#ifndef PARSER_H
#define PARSER_H

#include <string>
#include <vector>
#include <sensor_msgs/Imu.h>

class IMUParser
{
public:
    explicit IMUParser(char delimiter = ',');
    bool parse(const std::string& data, sensor_msgs::Imu& imu_msg);

private:
    char delimiter_;
    std::vector<std::string> tokens_;
};

#endif