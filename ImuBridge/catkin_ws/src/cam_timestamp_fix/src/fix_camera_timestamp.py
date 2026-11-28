#!/usr/bin/env python
import rospy
from sensor_msgs.msg import Image

def callback(msg):
    msg.header.stamp = rospy.Time.now()
    pub.publish(msg)

rospy.init_node('fix_camera_timestamp')
sub = rospy.Subscriber('/camera/image_raw', Image, callback)
pub = rospy.Publisher('/camera/image_raw_fixed', Image, queue_size=1)
rospy.spin()
