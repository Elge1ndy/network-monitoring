import sys
sys.path.insert(0, 'backend')
import database
from gns3_sync import sync_manager

client = sync_manager._get_client()
client.test_connection()
proj_id = database.get_setting('gns3_selected_project_id')
nodes = client.get_nodes(proj_id)
print(f"Total GNS3 nodes: {len(nodes)}")
for n in nodes:
    print(f"Name: {n['name']}, ID: {n.get('node_id')}, Node Type: {n.get('node_type')}, Console: {n.get('console')}")
    props = n.get('properties', {})
    if props:
        print(f"   Platform: {props.get('platform')}, Image: {props.get('image')}, Slots: {props.get('slot0')}, {props.get('slot1')}")
