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

# --- Парсинг аргументов командной строки ---
# Использование: ./record.sh [camera|camera_imu] [bag_name]
TYPE=${1:-camera}          # по умолчанию camera
BAG_NAME=${2:-}            # если не задан, в launch-файле будет использовано значение по умолчанию

# Выбор launch-файла в зависимости от типа
case $TYPE in
    camera)
        LAUNCH_FILE="record_camera.launch"
        ;;
    camera_imu)
        LAUNCH_FILE="record_camera_imu.launch"
        ;;
    *)
        echo "Ошибка: неизвестный тип '$TYPE'. Используйте 'camera' или 'camera_imu'."
        exit 1
        ;;
esac

# Формирование аргументов для roslaunch
LAUNCH_ARGS=""
if [ -n "$BAG_NAME" ]; then
    LAUNCH_ARGS="bag_name:=$BAG_NAME"
fi

# Запуск с опцией --screen и таймаутами
roslaunch --sigint-timeout=60.0 --sigterm-timeout=30.0 --screen "$SCRIPT_DIR/$LAUNCH_FILE" $LAUNCH_ARGS


wait
