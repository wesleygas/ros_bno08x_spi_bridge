# ROS2 BNO08x SPI Bridge

A ROS2 Humble node that interfaces with an ESP32-C3 via SPI to read BNO086 IMU data.

## Overview

This package provides a bridge between a high-speed SPI interface (connected to an ESP32-C3) and ROS2. The ESP32-C3 acts as an I2C-to-SPI bridge, handling the complex I2C communication with the BNO086 sensor and streaming the data to the Jetson (or other ROS2 host) via SPI.

## Hardware Setup

**Firmware**: The ESP32-C3 must be running the firmware from [wesleygas/esp32_bno08x_spi_bridge](https://github.com/wesleygas/esp32_bno08x_spi_bridge).

**Wiring (ESP32-C3 <-> Jetson)**:

| Signal | ESP32 Pin | Jetson Pin (Header) | Description |
| :--- | :--- | :--- | :--- |
| **MOSI** | GPIO 6 | Pin 19 (SPI1_MOSI) | Master Out Slave In |
| **MISO** | GPIO 5 | Pin 21 (SPI1_MISO) | Master In Slave Out |
| **SCK** | GPIO 4 | Pin 23 (SPI1_SCK) | SPI Clock |
| **SS** | GPIO 7 | Pin 24 (SPI1_CS0) | Slave Select |
| **GND** | GND | GND | Ground |

*Note: Pin numbers on Jetson may vary by model. Ensure you are using the correct SPI bus pins.*

## Prerequisites

- **ROS2 Humble**
- **Python 3**
- **spidev**: `sudo apt-get install python3-spidev`

## Installation

1. Clone this repository into your ROS2 workspace `src` directory:
   ```bash
   cd ~/ros2_ws/src
   git clone https://github.com/your-username/ros_bno08x_spi_bridge.git
   ```

2. Build the package:
   ```bash
   cd ~/ros2_ws
   colcon build --packages-select ros_bno08x_spi_bridge
   ```

3. Source the workspace:
   ```bash
   source install/setup.bash
   ```

## Usage

Run the bridge node:

```bash
ros2 run ros_bno08x_spi_bridge bridge_node
```

### Parameters

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `spi_bus` | `0` | SPI Bus index (e.g., 0 for `/dev/spidev0.x`) |
| `spi_device` | `0` | SPI Device index (e.g., 0 for `/dev/spidevX.0`) |
| `spi_speed_hz` | `4000000` | SPI Clock speed in Hz (Default: 4MHz) |
| `poll_rate_hz` | `100.0` | Frequency to poll the sensor (Hz) |
| `frame_id` | `imu_link` | Frame ID for published messages |

### Topics

- **/imu/data** (`sensor_msgs/msg/Imu`): Accelerometer, Gyroscope, and Orientation (Quaternion) data.
- **/imu/mag** (`sensor_msgs/msg/MagneticField`): Magnetometer data.

## Troubleshooting

- **Permission Denied**: If you get a permission error accessing `/dev/spidevX.Y`, add your user to the `spi` group (if it exists) or adjust permissions:
  ```bash
  sudo chmod 666 /dev/spidev0.0
  ```
- **All Zeros**: If the node logs "Received all zeros from SPI", check your wiring and ensure the ESP32 is powered and running the correct firmware.
