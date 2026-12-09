"""Place one stationary, cyan-framed sign in front of the warehouse spawn."""
import argparse
import itertools
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


def panel_xml(label, polarity='light_ink', reference_font=False, scale=1.):
    root = ET.Element('sdf', version='1.6')
    model = ET.SubElement(root, 'model', name='station_sign')
    ET.SubElement(model, 'static').text = 'true'
    link = ET.SubElement(model, 'link', name='face')

    def box(name, position, size, rgb):
        visual = ET.SubElement(link, 'visual', name=name)
        ET.SubElement(visual, 'pose').text = ' '.join(str(scale*v) for v in position) + ' 0 0 0'
        geometry = ET.SubElement(visual, 'geometry')
        ET.SubElement(ET.SubElement(geometry, 'box'), 'size').text = ' '.join(str(scale*v) for v in size)
        material = ET.SubElement(visual, 'material')
        for prop in ('ambient', 'diffuse', 'emissive'):
            ET.SubElement(material, prop).text = ' '.join(map(str, rgb)) + ' 1'

    bg, ink = (.025, .85) if polarity == 'light_ink' else (.85, .025)
    box('rim', (.010, 0, 0), (.01, .48, .48), (0, .7, .7))
    box('board', (0, 0, 0), (.012, .42, .42), [bg]*3)
    if label != 'blank':
        mask = Image.new('L', (32, 32))
        draw = ImageDraw.Draw(mask)
        if label == '1' and not reference_font:
            draw.line([(15, 7), (17, 5), (12, 26)], fill=255, width=4)
        else:
            font = ImageFont.truetype('DejaVuSans-Bold.ttf', 32)
            l, t, r, b = draw.textbbox((0, 0), label, font=font)
            draw.text(((32-r+l)/2-l, (32-b+t)/2-t), label, 255, font=font)
        for row in range(32):
            cols = [x for x in range(32) if mask.getpixel((x, row)) >= 100]
            for _, group in itertools.groupby(enumerate(cols), lambda pair: pair[1]-pair[0]):
                xs = [pair[1] for pair in group]
                box(f'stroke_{row}_{xs[0]}',
                    (-.009, (15.5-(xs[0]+xs[-1])/2)*.012, (15.5-row)*.012),
                    (.003, len(xs)*.012, .012), [ink]*3)
    return ET.tostring(root, encoding='unicode')


def install_panel(node, label, distance, offset, height, polarity='light_ink', reference_font=False):
    import rclpy
    from gazebo_msgs.srv import DeleteEntity, SpawnEntity

    def call(service, path, request):
        client = node.create_client(service, path)
        try:
            if not client.wait_for_service(timeout_sec=20):
                raise RuntimeError(f'{path} unavailable: start the Gazebo warehouse first')
            future = client.call_async(request)
            rclpy.spin_until_future_complete(node, future, timeout_sec=30)
            if not future.done():
                raise RuntimeError(f'{path} timeout')
            return future.result()
        finally:
            node.destroy_client(client)

    # Spawn/delete are provided by gazebo_ros_factory. A missing old sign is normal.
    for old_name in ('station_sign', 'station_sign_1', 'station_sign_2', 'station_sign_blank'):
        old = DeleteEntity.Request()
        old.name = old_name
        reply = call(DeleteEntity, '/delete_entity', old)
        if not reply.success and 'exist' not in reply.status_message.lower() and 'not found' not in reply.status_message.lower():
            raise RuntimeError(reply.status_message)
    request = SpawnEntity.Request()
    request.name = 'station_sign_' + label
    request.xml = panel_xml(label, polarity, reference_font, scale=.50)
    request.initial_pose.position.x = distance
    request.initial_pose.position.y = offset
    request.initial_pose.position.z = height
    request.initial_pose.orientation.w = 1.0
    reply = call(SpawnEntity, '/spawn_entity', request)
    if not reply.success:
        raise RuntimeError(reply.status_message)


if __name__ == '__main__':
    import rclpy
    parser = argparse.ArgumentParser()
    parser.add_argument('label', choices=('1', '2', 'blank'))
    args = parser.parse_args()
    rclpy.init()
    node = rclpy.create_node('place_station_sign')
    try:
        install_panel(node, args.label, .65, 0., .15)
        print('Station sign:', args.label)
    finally:
        node.destroy_node()
        rclpy.shutdown()
