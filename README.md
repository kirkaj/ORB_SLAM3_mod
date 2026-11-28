This repository is a fork of ORB-SLAM3 repo. The work pipeline refers to original one described in original framework page.
For calibration and general usage guide see original work.

Adjustments
-basic save/load implementation via launch config
-scripts for launching different scenarios (calibration and general run for Mono and MonoInertial modes)
-basic tools for IMU input as ROS node
-some minor fixes

How to use
1.Set up your environment/docker container with all dependencies needed (see original for more info)
2.Build the framework according original pipeline
3.Provide calibration files according your devices. Set path into .launch file.
Note: You are appreciated to use source configs provided here as example to examine the project

Noted issues
The Mono-Inertial mode provide stable launches. However, it still requires to implement some kind of synchronization for imu-to-slam input to make it useful in some way.

The licence refers to the one of original work. The work provided here relies on community adjustments provided before.
