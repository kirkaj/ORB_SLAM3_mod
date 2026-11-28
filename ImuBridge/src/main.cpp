// main.cpp
#include <ros/ros.h>
#include <sensor_msgs/Imu.h>
#include <QCoreApplication>
#include <QTimer>
#include <QDebug>
#include <csignal>
#include <cstring>
#include <iostream>

#include "socketListener.h"
#include "parser.h"
#include "publisher.h"

static bool g_shutdownRequested = false;

void signalHandler(int sig)
{
    if (sig == SIGINT || sig == SIGTERM)
    {
        g_shutdownRequested = true;
        QCoreApplication::quit();
    }
}

int main(int argc, char** argv)
{
    // Initialize ROS
    ros::init(argc, argv, "imu_udp_bridge", ros::init_options::NoSigintHandler);
    ros::NodeHandle nh("~");

    // Initialize Qt application (required for QUdpSocket event loop)
    QCoreApplication app(argc, argv);

    // Setup signal handling for graceful shutdown
    std::signal(SIGINT, signalHandler);
    std::signal(SIGTERM, signalHandler);

    // Read parameters
    int udpPort = 12345;
    nh.param<int>("udp_port", udpPort, 12345);

    std::string imuTopic = "/imu";
    nh.param<std::string>("imu_topic", imuTopic, "/imu");

    int queueSize = 10;
    nh.param<int>("queue_size", queueSize, 10);

    double publishRate = 100.0; 
    nh.param<double>("publish_rate", publishRate, 100.0);

    // Create UDP socket listener
    UDPSocketListener listener(udpPort);
    if (!listener.init())
    {
        ROS_ERROR("Failed to initialize UDP socket on port %d", udpPort);
        return 1;
    }
    ROS_INFO("UDP listener started on port %d", udpPort);

    // Create IMU parser
    IMUParser parser(',');

    // Create IMU publisher
    IMUPublisher publisher(nh, imuTopic, queueSize);
    if (!publisher.isReady())
    {
        ROS_WARN("IMU publisher initialized but no subscribers yet");
    }

    // Timer for polling UDP socket and publishing
    QTimer timer;
    timer.setInterval(static_cast<int>(1000.0 / publishRate));

    QObject::connect(&timer, &QTimer::timeout, [&]() {
        if (g_shutdownRequested || !ros::ok())
        {
            timer.stop();
            QCoreApplication::quit();
            return;
        }

        // Check if publisher is ready (has subscribers)
        if (!publisher.isReady())
        {
            // Still process, but we might skip publishing if no subscribers,
            // but we can still read to clear buffer.
            // For now, we still read and parse, but only publish if ready.
        }

        // Receive data
        char buffer[2048];
        struct sockaddr_in clientAddr;
        memset(&clientAddr, 0, sizeof(clientAddr));

        int bytesReceived = listener.receive(buffer, sizeof(buffer) - 1, clientAddr);
        if (bytesReceived > 0)
        {
            buffer[bytesReceived] = '\0';
            std::string data(buffer, bytesReceived);

            sensor_msgs::Imu imuMsg;
            // Set header
            imuMsg.header.stamp = ros::Time::now();
            imuMsg.header.frame_id = "imu_link";

            if (parser.parse(data, imuMsg))
            {
                if (publisher.isReady())
                {
                    if (!publisher.publish(imuMsg))
                    {
                        ROS_WARN_THROTTLE(5, "Failed to publish IMU message");
                    }
                }
                else
                {
                    ROS_DEBUG_THROTTLE(5, "No subscribers, message not published");
                }
            }
            else
            {
                ROS_WARN_THROTTLE(5, "Failed to parse incoming data: %s", data.c_str());
            }
        }
        else if (bytesReceived < 0)
        {
            // No data or error, just ignore
        }

        ros::spinOnce();
    });

    timer.start();

    ROS_INFO("IMU UDP bridge running. Press Ctrl+C to stop.");
    int ret = app.exec();

    // Cleanup
    listener.close();
    ROS_INFO("Shutting down IMU UDP bridge.");

    return ret;
}