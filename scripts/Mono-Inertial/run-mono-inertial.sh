#!/bin/bash

# 1. Загрузка окружения ROS
source /opt/ros/melodic/setup.bash </dev/null
source /ORB_SLAM3/ImuBridge/catkin_ws/devel/setup.bash

# 2. Исправление сетевых привязок ROS для Docker (--net=host)
export ROS_HOSTNAME=localhost
export ROS_MASTER_URI=http://localhost:11311

export ROS_PACKAGE_PATH=${ROS_PACKAGE_PATH}:/ORB_SLAM3/Examples_old/ROS
# 3. Отключение буферизации вывода Python/C++ (логи выводятся мгновенно)
export PYTHONUNBUFFERED=1

# 4. Настройки графики и библиотеки Qt/OpenCV
export QT_X11_NO_MITSHM=1
export LIBGL_ALWAYS_SOFTWARE=1

export LD_PRELOAD="/usr/local/lib/libopencv_core.so.405:/usr/local/lib/libopencv_imgproc.so.405"
# 5. Определение пути к скрипту и запуск
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Флаг --screen заставляет выводить логи нод прямо в консоль в реальном времени
roslaunch --sigint-timeout=60.0 --sigterm-timeout=30.0 --screen "$SCRIPT_DIR/slam-mono-inertial.launch" debug:=true
#roslaunch --screen "$SCRIPT_DIR/phone_to_slam_pipeline.launch"
#roslaunch --screen "$SCRIPT_DIR/cam_node.launch"

wait
