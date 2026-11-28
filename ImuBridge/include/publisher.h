#ifndef PUBLISHER_H
#define PUBLISHER_H

#include <ros/ros.h>
#include <sensor_msgs/Imu.h>

class IMUPublisher {
public:
    IMUPublisher(ros::NodeHandle& node, 
                 const std::string& topic = "/imu", 
                 int queue_size = 10)
        : publisher_(node.advertise<sensor_msgs::Imu>(topic, queue_size)),
          is_initialized_(true) {}

    bool isReady() const {
        return is_initialized_ && publisher_.getNumSubscribers() >= 0;
    }

    bool publish(const sensor_msgs::Imu& msg) {
        if (!is_initialized_) {
            ROS_WARN("IMUPublisher: publisher not initialized");
            return false;
        }
        publisher_.publish(msg);
        return true;
    }

private:
    ros::Publisher publisher_;  
    bool is_initialized_;       
};

#endif 