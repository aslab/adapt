# ASLab-UPM - A3Sys v3 - MyRobot in Gazebo: world, map and mission agree (BSD-3-Clause)
import os
import xml.etree.ElementTree as ET

import make_world as mw

PKG = mw.PKG


def test_world_file_is_generated_from_walls():
    with open(os.path.join(PKG, 'worlds', 'mine_gallery.sdf')) as f:
        assert f.read() == mw.world_sdf(), 'worlds/mine_gallery.sdf is out of date: run tools/make_world.py'


def test_map_matches_walls():
    w, h, occ = mw.occupancy()
    with open(os.path.join(PKG, 'maps', 'mine_gallery.pgm'), 'rb') as f:
        data = f.read()
    header = f'{w} {h}\n255\n'.encode()
    assert header in data
    body = data[data.index(header) + len(header):]
    assert len(body) == w * h
    # the cell of the start pose: free; the middle of the rock block: occupied
    i, j = mw.cell(*mw.START[:2])
    assert body[(h - 1 - j) * w + i] == 254
    i, j = mw.cell(18.0, 10.0)
    assert body[(h - 1 - j) * w + i] == 0


def test_mission_points_are_free_and_amcl_starts_at_start():
    w, h, occ = mw.occupancy()
    free = mw.free_space(w, h, occ, mw.cell(*mw.START[:2]))
    assert mw.check_waypoints(mw.MISSION, w, h, occ, free) == []


def test_sdf_files_are_well_formed():
    for path in ('worlds/mine_gallery.sdf', 'models/pioneer2at/model.sdf', 'models/pioneer2at/model.config'):
        ET.parse(os.path.join(PKG, path))
    model = ET.parse(os.path.join(PKG, 'models', 'pioneer2at', 'model.sdf')).getroot()
    sensors = {s.get('name'): s for s in model.iter('sensor')}
    assert sensors['lidar'].get('type') == 'gpu_lidar'
    assert sensors['lidar'].findtext('frame_id') == 'laser'
    assert sensors['camera'].get('type') == 'rgbd_camera'
    assert sensors['camera'].findtext('frame_id') == 'camera_link'
    drive = [p for p in model.iter('plugin') if p.get('name') == 'gz::sim::systems::DiffDrive'][0]
    assert len(drive.findall('left_joint')) == 2 and len(drive.findall('right_joint')) == 2
