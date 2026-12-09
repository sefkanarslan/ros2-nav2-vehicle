# TurtleBot3 ile ROS 2 navigasyonu

Bu çalışma alanı TurtleBot3 Waffle simülasyonunda lazerle haritalama, EKF odometrisi ve Nav2 ile hedefe gitmek için hazırlanmıştır. Hedef ortam Ubuntu 22.04 ve ROS 2 Humble'dır.

| Başlatıcı | Kullanım |
|---|---|
| autonomous_vehicle_bringup.launch.py | Gazebo Classic, EKF, SLAM, Nav2 ve RViz |
| otonom_baslat.launch.py | Harici simülatör veya sensörlerle EKF, SLAM ve Nav2 |
| launch/slam.launch.py | Çalışma alanından bağımsız SLAM düğümü |

## Kurulum

ROS 2 Humble, rosdep ve colcon bulunan bir terminalde deponun kök dizinine geçin. WSL ile Docker kullanıyorsanız bu komutları kaynakların bağlandığı container içinde çalıştırın.

```bash
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
export TURTLEBOT3_MODEL=waffle
ros2 launch autonomous_vehicle autonomous_vehicle_bringup.launch.py
```

Varsayılan ayarlar Gazebo sunucusunu ve RViz'i açar. Gazebo penceresi için aynı komuta `headless:=false gazebo_gui:=true` ekleyin. Farklı bir Gazebo Classic dünyası için `world:=/tam/yol/ortam.world` kullanın. Harici simülasyon çalışıyorsa `use_sim_gazebo:=false` seçeneğini ekleyin. RViz'i kapatmak için `use_rviz:=false` kullanın.

## Çalışma kontrolü

Aynı ROS ortamında ikinci terminal açın. Simülasyon saatinin ilerlediğini, lazer ölçümü geldiğini ve SLAM dönüşümünün oluştuğunu kontrol edin.

```bash
ros2 topic hz /clock
# Sonraki kontrole geçmek için Ctrl+C
ros2 topic hz /scan
ros2 run tf2_ros tf2_echo map base_footprint
ros2 lifecycle get /controller_server
```

RViz'de harita oluştuktan ve controller_server active durumuna geçtikten sonra bilinen, boş bir noktaya Nav2 Goal verin. Başlangıç konumundan hedefe giden yolu ve robotun hareketini izleyin. EKF çıktısını /odometry/filtered üzerinden izleyebilirsiniz.
