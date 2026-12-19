import sys
sys.path.insert(0, 'backend')
import database

devs = database.get_all_devices()
print(f"Total devices in DB: {len(devs)}")
for d in devs:
    print(f"ID: {d['id']}, Name: {d['name']}, IP: {d['ip_address']}, Type: {d['device_type']}, Status: {d['status']}, GNS3_ID: {d.get('gns3_node_id')}, Power: {d.get('power_state')}")
