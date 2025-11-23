#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, MagneticField
from std_msgs.msg import Header
import spidev
import struct
import time
import math

class BridgeNode(Node):
    def __init__(self):
        super().__init__('bridge_node')
        
        # Parameters
        self.declare_parameter('spi_bus', 0)
        self.declare_parameter('spi_device', 0)
        self.declare_parameter('spi_speed_hz', 4000000) # 4MHz
        self.declare_parameter('poll_rate_hz', 150.0)
        self.declare_parameter('frame_id', 'imu_link')
        
        self.spi_bus = self.get_parameter('spi_bus').value
        self.spi_device = self.get_parameter('spi_device').value
        self.spi_speed = self.get_parameter('spi_speed_hz').value
        self.poll_rate = self.get_parameter('poll_rate_hz').value
        self.frame_id = self.get_parameter('frame_id').value

        self.last_timestamp = None
        
        # SPI Setup
        try:
            self.spi = spidev.SpiDev()
            self.spi.open(self.spi_bus, self.spi_device)
            self.spi.max_speed_hz = self.spi_speed
            self.spi.mode = 0
            self.get_logger().info(f'SPI initialized on bus {self.spi_bus}, device {self.spi_device} at {self.spi_speed}Hz')
        except Exception as e:
            self.get_logger().error(f'Failed to initialize SPI: {e}')
            # We might want to exit or retry, but for now let's just log error
            # In a real scenario, we might want to raise SystemExit
            
        # Publishers
        self.imu_pub = self.create_publisher(Imu, '/imu/data', 10)
        self.mag_pub = self.create_publisher(MagneticField, '/imu/mag', 10)
        
        # Timer
        self.timer = self.create_timer(1.0 / self.poll_rate, self.timer_callback)
        
        # Data structure format: 60 bytes
        # 4f (Quat I, J, K, Real)
        # 1f (Accuracy)
        # 3f (Accel X, Y, Z)
        # 3f (Gyro X, Y, Z)
        # 3f (Mag X, Y, Z)
        # 1I (Timestamp)
        self.struct_fmt = '<ffffffffffffffI' # Little-endian (14 floats, 1 uint32)
        self.struct_size = struct.calcsize(self.struct_fmt)
        
        if self.struct_size != 60:
             self.get_logger().error(f'Struct size mismatch! Expected 60, got {self.struct_size}')

    def timer_callback(self):
        if not hasattr(self, 'spi'):
            return

        try:
            # Read 60 bytes
            # We send 60 dummy bytes (0x00) to clock out data from slave
            resp = self.spi.xfer2([0x00] * 60)
            
            # Convert list of ints to bytes
            data_bytes = bytes(resp)
            
            # Unpack
            unpacked = struct.unpack(self.struct_fmt, data_bytes)
            
            # Extract data
            quat_i, quat_j, quat_k, quat_real = unpacked[0:4]
            quat_acc = unpacked[4]
            accel_x, accel_y, accel_z = unpacked[5:8]
            gyro_x, gyro_y, gyro_z = unpacked[8:11]
            mag_x, mag_y, mag_z = unpacked[11:14]
            timestamp = unpacked[14]

            if(self.last_timestamp is not None and self.last_timestamp == timestamp):
                self.get_logger().debug('Received same timestamp from SPI', throttle_duration_sec=1.0)
                return
            self.last_timestamp = timestamp
            
            # Check for all zeros (likely no data or disconnected)
            if all(v == 0 for v in resp):
                self.get_logger().debug('Received all zeros from SPI', throttle_duration_sec=1.0)
                return

            now = self.get_clock().now().to_msg()
            
            # Publish IMU
            imu_msg = Imu()
            imu_msg.header.stamp = now
            imu_msg.header.frame_id = self.frame_id
            
            # Orientation
            imu_msg.orientation.x = quat_i
            imu_msg.orientation.y = quat_j
            imu_msg.orientation.z = quat_k
            imu_msg.orientation.w = quat_real
            
            # Angular Velocity
            imu_msg.angular_velocity.x = gyro_x
            imu_msg.angular_velocity.y = gyro_y
            imu_msg.angular_velocity.z = gyro_z
            
            # Linear Acceleration
            imu_msg.linear_acceleration.x = accel_x
            imu_msg.linear_acceleration.y = accel_y
            imu_msg.linear_acceleration.z = accel_z
            
            # TODO: Set covariances if known
            
            self.imu_pub.publish(imu_msg)
            
            # Publish Mag
            mag_msg = MagneticField()
            mag_msg.header.stamp = now
            mag_msg.header.frame_id = self.frame_id
            
            mag_msg.magnetic_field.x = mag_x
            mag_msg.magnetic_field.y = mag_y
            mag_msg.magnetic_field.z = mag_z
            
            self.mag_pub.publish(mag_msg)
            
        except Exception as e:
            self.get_logger().error(f'Error in SPI transaction: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = BridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if hasattr(node, 'spi'):
            node.spi.close()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
