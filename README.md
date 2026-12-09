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

## Depo robotu

Depo dünyasında dört raf, bir taşıma kasası ve bir teslimat noktası bulunur. Robot (0, 0) noktasından başlar. Kasa doğrudan yolu kapatır. Teslimat betiği başlangıç yönünde 2,15 m uzaktaki hedefi Nav2'ye verir. Nav2, SLAM haritası ve lazer gözlemleriyle kasanın çevresinden yol planlar.

Yukarıdaki derlemeden sonra, çalışma alanının kökünde şu komutla Gazebo ve RViz'i açın.

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch autonomous_vehicle warehouse.launch.py headless:=false gazebo_gui:=true
```

Yeni açılmış simülasyonda otomatik teslimatı başlatmak için aynı container'da ikinci bir terminal açın. Çalışma alanının kökünde çalıştırın.

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
python3 tests/warehouse_delivery.py
```

RViz'de /scan, /map ve /plan katmanları engelin algılanmasını ve seçilen rotayı gösterir. Test; Nav2 sonucu, hedef hatası, odometriye göre yol uzunluğu, kasanın yanından geçerken yanal sapma ve robot merkeziyle kasa yüzeyi arasındaki en küçük örneklenmiş mesafeyi raporlar. Son ölçüm gövde kenarından açıklık veya fiziksel temas sensörü ölçümü değildir. Farklı bir hedefi elle denemek için RViz'in Nav2 Goal aracını kullanın. Otomatik testi tekrarlamadan önce simülasyonu yeniden başlatın.
