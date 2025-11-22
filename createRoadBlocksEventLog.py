import json
import random
import os
import datetime
from uuid import uuid4
import urllib.request
import json

def send_event_to_localhost(event):
    """Send a traffic event to a local HTTP server."""
    url = "http://localhost:3000/trafficEvents"
    headers = {"Content-Type": "application/json"}

    try:
        json_data = json.dumps(event).encode('utf-8')
        req = urllib.request.Request(url, data=json_data, headers=headers, method='POST')

        with urllib.request.urlopen(req) as response:
            print(f"req sent to {url} → {response.read().decode('utf-8')}")

    except Exception as e:
        print(f"error sending to {url}: {e}")





IRON_MAN_ZONE = {
    'min_x': -15,
    'max_x': 15,
    'min_y': -15,
    'max_y': 15
}

propagation_chance = 0.05
min_duration = 10 # mins
max_duration = 30 # mins

ROADS = {}
INTERSECTIONS = {}


def load_city_data(file_path):
    if not os.path.exists(file_path):
        print(f"Error: file not found at {file_path}")
        return {}, {}

    with open(file_path, 'r') as f:
        data = json.load(f)

    intersections_map = {}
    for intersection in data.get('intersections', []):
        intersections_map[intersection['id']] = {
            'coords': tuple(intersection['coords']),
            'connected_roads': []
        }

    roads_map = {}
    road_counter = 1
    
    for road in data.get('roads', []):
        from_id = road['from']
        to_id = road['to']
        road_id = road['id']
        
        if from_id not in intersections_map or to_id not in intersections_map:
            print(f"Warning: Skipping road between {from_id} and {to_id}. One or both intersections missing.")
            continue
            
        
        roads_map[road_id] = {
            'intersections': [from_id, to_id],
            'status': 'OPEN',
            'end_time': None,
            'original_duration': None,
            'block_id': None,
            'reason': 'OPEN'
        }
        
        intersections_map[from_id]['connected_roads'].append(road_id)
        intersections_map[to_id]['connected_roads'].append(road_id)
        
        road_counter += 1
        
    print(f"Loaded {len(roads_map)} roads and {len(intersections_map)} intersections from {file_path}.")
    
    return roads_map, intersections_map


def is_within_iron_man_zone(road_data):
    for intersection_id in road_data['intersections']:
        coords = INTERSECTIONS[intersection_id]['coords']
        x, y = coords
        if (IRON_MAN_ZONE['min_x'] <= x <= IRON_MAN_ZONE['max_x'] and
                IRON_MAN_ZONE['min_y'] <= y <= IRON_MAN_ZONE['max_y']):
            return True
    return False

def format_timestamp(dt):
    return dt.astimezone(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')

def create_block_event(current_time, road_id, duration_minutes, reason, parent_block_id=None):
    """Generates a BLOCKED event dictionary and updates internal road state."""
    end_time = current_time + datetime.timedelta(minutes=duration_minutes)

    # Update internal road state
    ROADS[road_id].update({
        'status': 'BLOCKED',
        'end_time': end_time,
        'original_duration': duration_minutes,
        'block_id': str(uuid4()), # Unique ID for this specific blockage instance
        'reason': reason
    })
    
    return {
        "id": str(uuid4()),
        "road_id": road_id,
        "event_type": "BLOCKED",
        "timestamp": format_timestamp(current_time),
        "block_details": {
            "block_id": ROADS[road_id]['block_id'],
            "start_timestamp": format_timestamp(current_time),
            "estimated_end_timestamp": format_timestamp(end_time),
            "duration_minutes": duration_minutes,
            "reason": reason,
            "parent_block_id": parent_block_id
        }
    }

def create_unblock_event(current_time, road_id):
    
    current_block_id = ROADS[road_id]['block_id'] 
    
    # Reset internal road state
    ROADS[road_id].update({
        'status': 'OPEN',
        'end_time': None,
        'block_id': None,
        'reason': 'OPEN'
    })
    
    return {
        "id": str(uuid4()),
        "road_id": road_id,
        "event_type": "UNBLOCKED",
        "timestamp": format_timestamp(current_time),
        "block_details": {
            "block_id": current_block_id, 
            "duration_minutes": 0, 
            "reason": "Clear"
        }
    }

def propagate_blockage(current_time, road_id, log):
    road = ROADS[road_id]
    
    for intersection_id in road['intersections']:
        
        connected_roads = INTERSECTIONS[intersection_id]['connected_roads']
        
        for neighbor_road_id in connected_roads:
            if neighbor_road_id == road_id:
                continue # Skip the road that just got blocked
                
            neighbor_road = ROADS[neighbor_road_id]
            
            # Check if the neighbor road is OPEN and if the spread chance hits
            if neighbor_road['status'] == 'OPEN' and random.random() < propagation_chance:
                duration = random.randint(min_duration, max_duration)
                
                print(f"[{format_timestamp(current_time)}] SPILLOVER: {neighbor_road_id} blocked (50% chance hit). Duration: {duration} min.")
                
                # Create a new blocked event for the neighbor road
                block_event = create_block_event(
                    current_time, 
                    neighbor_road_id, 
                    duration, 
                    "Traffic Spillover", 
                    parent_block_id=road['block_id']
                )
                log.append(block_event)
                send_event_to_localhost(block_event)


def run_simulation(duration_hours=24, time_step_minutes=5):
    global ROADS
    
    current_time = datetime.datetime(2025, 6, 7, 12, 00)
    simulation_end_time = current_time + datetime.timedelta(hours=duration_hours)
    event_log = []
    
    print(f"Starting simulation from {format_timestamp(current_time)} for {duration_hours} hours...")

    initial_block_duration = 3600 #iron man duration set to > 24 hours
    iron_man_block_id = str(uuid4())
    
    for road_id in list(ROADS.keys()):
        road_data = ROADS[road_id]
        
        if is_within_iron_man_zone(road_data):
            print(f"INIT: {road_id} permanently blocked due to IRON_MAN event.")
            
            # Create the initial permanent BLOCKED event
            event = create_block_event(
                current_time, 
                road_id, 
                initial_block_duration, 
                "IRON_MAN Race",
                parent_block_id=iron_man_block_id
            )
            event_log.append(event)
            send_event_to_localhost(event)
            propagate_blockage(current_time, road_id, event_log)
    

    while current_time < simulation_end_time:
        current_time += datetime.timedelta(minutes=time_step_minutes)

        for road_id, road_data in list(ROADS.items()):
            if road_data['status'] == 'BLOCKED':
                propagate_blockage(current_time, road_id, event_log)
            
        for road_id, road_data in list(ROADS.items()):
                
            if road_data['status'] == 'BLOCKED' and road_data['end_time'] and current_time >= road_data['end_time']:
                    
                # Check if it is a permanent IRON_MAN block (preventing unblock)
                if road_data['reason'] == "IRON_MAN Race":
                    continue 
                        
                print(f"[{format_timestamp(current_time)}] CLEAR: {road_id} cleared (End time reached).")
                    
                # Generate UNBLOCKED event
                unblock_event = create_unblock_event(current_time, road_id)
                event_log.append(unblock_event)
                send_event_to_localhost(unblock_event)
                    
                original_duration = road_data.get('original_duration')
                    
                if original_duration is not None and random.random() < propagation_chance:
                    reblock_duration = max(1, int(original_duration * 0.5)) # Ensure duration is at least 1 min
                        
                    print(f"[{format_timestamp(current_time)}] RE-BLOCK: {road_id} re-blocked (50% chance hit). Duration: {reblock_duration} min.")
                        
                    # Generate new BLOCKED event
                    block_event = create_block_event(
                        current_time, 
                        road_id, 
                        reblock_duration, 
                        "Recurring Congestion"
                    )
                    event_log.append(block_event)
                    send_event_to_localhost(event)

                    propagate_blockage(current_time, road_id, event_log)
        
    print(f"\nSimulation finished after {duration_hours} hours. Total events: {len(event_log)}")
    
    # 5. Save Event Log to JSON File
    output_filename = 'traffic_events.json'
    with open(output_filename, 'w') as f:
        json.dump(event_log, f, indent=4)
        
    print(f"Log saved to '{output_filename}'")


if __name__ == '__main__':
    city_data_file = 'city.json'
    ROADS, INTERSECTIONS = load_city_data(city_data_file)
    if ROADS:
        # Run simulation for 24 hours, checking every 5 minutes
        run_simulation(duration_hours=24, time_step_minutes=5)
    else:
        print("Cannot run simulation due to data loading error.")