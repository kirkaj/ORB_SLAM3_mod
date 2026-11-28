#!/usr/bin/env python
# -*- coding: utf-8 -*-
import rospy
from sensor_msgs.msg import Image, Imu
import collections
import sys
import signal
import time
import threading

class SyncMonitor:
    def __init__(self):
        self.imu_buffer = collections.deque()
        self.buffer_lock = threading.Lock()   # защита доступа к буферу
        self.frame_count = 0
        self.matched_count = 0
        self.imu_timeout = rospy.Duration(0.05)   # 50 мс допуска
        self.last_frame_time = None

        # Подписки на топики
        self.imu_sub = rospy.Subscriber('/imu', Imu, self.imu_callback)
        self.image_sub = rospy.Subscriber('/camera/image_raw', Image, self.image_callback)

        # Таймер для вывода статистики каждые 5 секунд
        self.stat_timer = rospy.Timer(rospy.Duration(5), self.print_stats)

        # Регистрируем функцию, которая будет вызвана при завершении узла
        rospy.on_shutdown(self.shutdown)

        rospy.loginfo("Монитор синхронизации запущен. Ожидание кадров...")

    def imu_callback(self, msg):
        """Колбэк IMU – добавляет временную метку в буфер."""
        with self.buffer_lock:
            self.imu_buffer.append(msg.header.stamp)
            # Ограничиваем размер буфера, чтобы не переполнялся
            if len(self.imu_buffer) > 1000:
                self.imu_buffer.popleft()
        rospy.logdebug("IMU получено, буфер: %d", len(self.imu_buffer))

    def image_callback(self, msg):
        """Колбэк изображения – проверяет синхронизацию с IMU."""
        self.frame_count += 1
        self.last_frame_time = time.time()
        stamp = msg.header.stamp

        # Безопасно копируем буфер под блокировкой, затем итерируем по копии
        with self.buffer_lock:
            imu_stamps = list(self.imu_buffer)   # создаём копию списка

        found = False
        for imu_stamp in imu_stamps:
            if abs((imu_stamp - stamp).to_sec()) <= self.imu_timeout.to_sec():
                found = True
                self.matched_count += 1
                break

        if found:
            rospy.loginfo("Кадр #{} (stamp {:.3f}) синхронизирован с IMU".format(
                self.frame_count, stamp.to_sec()))
        else:
            rospy.logwarn("Кадр #{} (stamp {:.3f}) – НЕТ IMU в допуске {:.3f} с".format(
                self.frame_count, stamp.to_sec(), self.imu_timeout.to_sec()))

        rospy.logdebug("Всего кадров: %d", self.frame_count)

    def print_stats(self, event):
        """Периодический вывод статистики."""
        if self.frame_count == 0:
            rospy.loginfo("Статистика: кадров пока нет")
            return
        ratio = float(self.matched_count) / self.frame_count * 100
        rospy.loginfo("Статистика: кадров={}, синхронизировано={} ({:.1f}%)".format(
            self.frame_count, self.matched_count, ratio))

    def shutdown(self):
        """Корректное завершение: остановка таймера и вывод итогов."""
        rospy.loginfo("Остановка монитора синхронизации...")
        if hasattr(self, 'stat_timer') and self.stat_timer:
            self.stat_timer.shutdown()
        # Финальная статистика
        if self.frame_count > 0:
            ratio = float(self.matched_count) / self.frame_count * 100
            rospy.loginfo("Итог: кадров={}, синхронизировано={} ({:.1f}%)".format(
                self.frame_count, self.matched_count, ratio))
        else:
            rospy.loginfo("Итог: кадров не было.")

def signal_handler(sig, frame):
    """Обработчик Ctrl+C – инициирует завершение узла."""
    rospy.loginfo("Получен сигнал прерывания (Ctrl+C), завершаем работу...")
    rospy.signal_shutdown('Ctrl+C pressed')

if __name__ == '__main__':
    rospy.init_node('sync_monitor')
    monitor = SyncMonitor()

    # Устанавливаем перехват сигнала SIGINT (Ctrl+C)
    signal.signal(signal.SIGINT, signal_handler)

    # Цикл с проверкой флага завершения вместо rospy.spin()
    rate = rospy.Rate(10)   # 10 Гц
    while not rospy.is_shutdown():
        rate.sleep()

    rospy.loginfo("Узел завершён.")