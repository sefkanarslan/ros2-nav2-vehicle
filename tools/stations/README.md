# Sabit robotla istasyon panosu okuma

ROS 2 Humble ve Gazebo Classic depo simülasyonunu başlatın. Waffle ilk konumunda sabit durmalı. Kaynak deposunun kök dizininde, aynı container içinde ayrı terminaller açın. Her terminalde önce ROS ortamını yükleyin.

```bash
source /opt/ros/humble/setup.bash
cd /root/ros2_ws/github_nav2_vehicle
source install/setup.bash
```

Okuyucu, eski Edge AI paketinizdeki ONNX modeli ve yanındaki .onnx.data ağırlıklarını kullanır. Kamera konusu varsayılan olarak /camera/image_raw seçilidir. ONNX Runtime, NumPy, OpenCV, cv_bridge, Pillow ve DejaVu Sans Bold fontu gereklidir.

```bash
python3 tools/stations/reader.py --model /root/ros2_ws/edge_ai_demo/models/robust_model.onnx
```

Başka bir terminalde aşağıdaki komutları, her panoyu izledikten sonra sırayla çalıştırın.

```bash
python3 tools/stations/panel.py 1
python3 tools/stations/panel.py 2
python3 tools/stations/panel.py blank
```

Her çağrı önceki panoyu değiştirir. Sonucu RViz Image ekranında /station/annotated üzerinden veya terminalde ros2 topic echo /station/reading ile izleyin. Okuyucu camgöbeği çerçeveyi bulur, ortadaki rakamı ayırır, ölçekler ve 28×28 siyah görüntüye ortalar. Ardışık üç görüntü aynı istasyonu en az 0,80 güvenle verirse confirmed yayımlar. Boş veya görünmeyen panoda station alanı null olur. Bu demo hareket komutu yayımlamaz.
