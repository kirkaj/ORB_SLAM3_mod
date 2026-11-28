#!/usr/bin/env python
# -*- coding: utf-8 -*-

import socket
import json
import sys
import select
import time

import rospy
from sensor_msgs.msg import Imu
from std_msgs.msg import Header

class ImuUdpBridge:
    """
    ROS-нода для приёма данных IMU по UDP в формате JSON и публикации в топик /imu.
    """

    def __init__(self):


        # Параметры ноды (можно переопределить через launch-файл или командную строку)
        self.udp_ip = rospy.get_param("~udp_ip", "0.0.0.0")
        self.udp_port = rospy.get_param("~udp_port", 12345)
        self.buffer_size = rospy.get_param("~buffer_size", 4096)
        self.topic_name = rospy.get_param("~topic_name", "/imu")
        self.frame_id = rospy.get_param("~frame_id", "imu_link")

        # Инициализация ROS-ноды
        rospy.init_node("imu_udp_bridge", anonymous=False)
        rospy.loginfo("Запуск IMU UDP Bridge на %s:%d", self.udp_ip, self.udp_port)

        # Создание издателя
        self.publisher = rospy.Publisher(self.topic_name, Imu, queue_size=10)

        test_msg = Imu()
        test_msg.header.stamp = rospy.Time.now()
        test_msg.header.frame_id = self.frame_id
        self.publisher.publish(test_msg)
        rospy.loginfo("Тестовое сообщение опубликовано для создания топика")

        # Создание UDP-сокета
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Устанавливаем тайм-аут, чтобы не блокироваться навсегда (позволяет проверять shutdown)
        self.sock.settimeout(0.5)  # полсекунды
        self.sock.bind((self.udp_ip, self.udp_port))

        # Регистрируем функцию закрытия сокета при завершении ноды
        rospy.on_shutdown(self.shutdown_hook)

        rospy.loginfo("Сокет привязан. Ожидание данных...")
    def shutdown_hook(self):
        """Корректно закрывает сокет при завершении ноды."""
        if self.sock:
            self.sock.close()
            rospy.loginfo("Сокет закрыт.")

    def parse_imu_data(self, data):
        raw_str = data.decode('utf-8', errors='ignore').strip()
        rospy.loginfo("RAW received: %s", raw_str)  # всегда видно в консоли

        # Если пришло несколько строк (разделённых \n)
        lines = raw_str.split('\n')
        messages = []

        for line in lines:
            line = line.strip()
            if not line:
                continue  # пустая строка

            # Пытаемся разобрать как CSV (6 чисел через запятую)
            parts = line.split(',')
            if len(parts) != 6:
                rospy.logwarn("Ожидалось 6 чисел, получено %d: %s", len(parts), line)
                continue

            try:
                values = [float(p) for p in parts]
            except ValueError as e:
                rospy.logwarn("Ошибка преобразования чисел в строке '%s': %s", line, e)
                continue

            # Создаём сообщение IMU
            imu_msg = Imu()
            imu_msg.header = Header()
            imu_msg.header.stamp = rospy.Time.now()
            imu_msg.header.frame_id = self.frame_id

            # Предполагаем порядок: ax, ay, az, gx, gy, gz? 
            # Но по вашей строке: -0.00213, -0.000133, 0.00186, 0.01796, -0.02769, 0.00577
            # Скорее всего: angular_velocity (x,y,z) и linear_acceleration (x,y,z)

            #ZXY for everything 
            imu_msg.angular_velocity.x = values[0]
            imu_msg.angular_velocity.y = values[1]
            imu_msg.angular_velocity.z = values[2]
            imu_msg.linear_acceleration.x = values[3]
            imu_msg.linear_acceleration.y = values[4]
            imu_msg.linear_acceleration.z = values[5]

            messages.append(imu_msg)

        return messages

    def run(self):
        """Основной цикл приёма и публикации."""
        while not rospy.is_shutdown():
            try:
                data, addr = self.sock.recvfrom(self.buffer_size)
                rospy.logdebug("Получено %d байт от %s", len(data), addr)
            except socket.timeout:
                # Тайм-аут позволяет проверить состояние shutdown
                continue
            except socket.error as e:
                rospy.logerr("Ошибка сокета: %s", e)
                # Небольшая пауза, чтобы избежать спама ошибок
                rospy.sleep(0.1)
                continue

            # Обработка полученных данных
            imu_messages = self.parse_imu_data(data)
            for imu_msg in imu_messages:
                if imu_msg is not None:
                    self.publisher.publish(imu_msg)
                    rospy.logdebug("Опубликовано сообщение IMU")



def main():
    try:
        bridge = ImuUdpBridge()
        bridge.run()
    except rospy.ROSInterruptException:
        pass
    except Exception as e:
        rospy.logerr("Необработанное исключение: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()