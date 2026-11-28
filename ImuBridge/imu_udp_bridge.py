#!/usr/bin/env python
# -*- coding: utf-8 -*-

import socket
import rospy
from sensor_msgs.msg import Imu
from std_msgs.msg import Header
import numpy as np

class ImuUdpBridge:
    def __init__(self):
        self.udp_ip = rospy.get_param("~udp_ip", "0.0.0.0")
        self.udp_port = rospy.get_param("~udp_port", 12345)
        self.buffer_size = rospy.get_param("~buffer_size", 4096)
        self.topic_name = rospy.get_param("~topic_name", "/imu")
        self.frame_id = rospy.get_param("~frame_id", "imu_link")
        # Порядок полей: True = [gx, gy, gz, ax, ay, az], False = [ax, ay, az, gx, gy, gz]
        self.data_order_gyro_first = rospy.get_param("~data_order_gyro_first", False)
        # Коэффициенты масштабирования (если данные приходят в других единицах)
        self.gyro_scale = rospy.get_param("~gyro_scale", 1.0)
        self.accel_scale = rospy.get_param("~accel_scale", 1.0)

        rospy.init_node("imu_udp_bridge", anonymous=False)
        self.publisher = rospy.Publisher(self.topic_name, Imu, queue_size=100)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.settimeout(0.5)
        self.sock.bind((self.udp_ip, self.udp_port))

        rospy.on_shutdown(self.shutdown_hook)
        rospy.loginfo("IMU UDP Bridge запущен на %s:%d", self.udp_ip, self.udp_port)

    def shutdown_hook(self):
        if self.sock:
            self.sock.close()

    def parse_imu_data(self, data, timestamp_ns=None):
        """Парсинг CSV-строки с IMU-данными."""
        raw_str = data.decode('utf-8', errors='ignore').strip()
        lines = raw_str.split('\n')
        messages = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            parts = line.split(',')
            if len(parts) != 6:
                rospy.logwarn("Ожидалось 6 чисел, получено %d: %s", len(parts), line)
                continue

            try:
                values = [float(p) for p in parts]
            except ValueError as e:
                rospy.logwarn("Ошибка преобразования: %s", e)
                continue

            imu_msg = Imu()
            imu_msg.header = Header()
            # Используем реальный штамп времени (если передан)
            if timestamp_ns is not None:
                imu_msg.header.stamp = rospy.Time.from_sec(timestamp_ns / 1e9)
            else:
                imu_msg.header.stamp = rospy.Time.now()
            imu_msg.header.frame_id = self.frame_id

            # Правильный порядок полей
            if self.data_order_gyro_first:
                # [gx, gy, gz, ax, ay, az]
                imu_msg.angular_velocity.x = values[0] * self.gyro_scale
                imu_msg.angular_velocity.y = values[1] * self.gyro_scale
                imu_msg.angular_velocity.z = values[2] * self.gyro_scale
                imu_msg.linear_acceleration.x = values[3] * self.accel_scale
                imu_msg.linear_acceleration.y = values[4] * self.accel_scale
                imu_msg.linear_acceleration.z = values[5] * self.accel_scale
            else:
                # [ax, ay, az, gx, gy, gz] (по умолчанию)
                imu_msg.linear_acceleration.x = values[0] * self.accel_scale
                imu_msg.linear_acceleration.y = values[1] * self.accel_scale
                imu_msg.linear_acceleration.z = values[2] * self.accel_scale
                imu_msg.angular_velocity.x = values[3] * self.gyro_scale
                imu_msg.angular_velocity.y = values[4] * self.gyro_scale
                imu_msg.angular_velocity.z = values[5] * self.gyro_scale

            # Ковариационные матрицы (опционально, но рекомендуется)
            imu_msg.angular_velocity_covariance = [0.0] * 9
            imu_msg.linear_acceleration_covariance = [0.0] * 9

            messages.append(imu_msg)

        return messages

    def run(self):
        while not rospy.is_shutdown():
            try:
                data, addr = self.sock.recvfrom(self.buffer_size)
                # Если данные содержат штамп времени — извлеките его
                # Например, если формат: "timestamp,ax,ay,az,gx,gy,gz"
                imu_messages = self.parse_imu_data(data)
                for imu_msg in imu_messages:
                    self.publisher.publish(imu_msg)
            except socket.timeout:
                continue
            except socket.error as e:
                rospy.logerr("Ошибка сокета: %s", e)
                rospy.sleep(0.1)

if __name__ == "__main__":
    try:
        bridge = ImuUdpBridge()
        bridge.run()
    except rospy.ROSInterruptException:
        pass