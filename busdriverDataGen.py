import json
import random
import datetime
from uuid import uuid4


DRIVERS = [chr(ord('A') + i) for i in range(10)]   # A..J
ROUTES = [f"R{i}" for i in range(1, 21)]           # Example routes R1..R20

driver_state = {
    d: {
        "status": "AVAILABLE",
        "busy_until": None,
        "current_route": None
    }
    for d in DRIVERS
}

def fmt(dt):
    """Format timestamp to iso UTC Z format."""
    return dt.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def create_available_event(time, driver):
    return {
        "id": str(uuid4()),
        "driver_id": driver,
        "event_type": "AVAILABLE",
        "timestamp": fmt(time),
        "details": {
            "status": "AVAILABLE"
        }
    }


def create_unavailable_event(time, driver, route, duration):
    end_time = time + datetime.timedelta(minutes=duration)
    return {
        "id": str(uuid4()),
        "driver_id": driver,
        "event_type": "UNAVAILABLE",
        "timestamp": fmt(time),
        "details": {
            "route": route,
            "duration_minutes": duration,
            "estimated_end": fmt(end_time)
        }
    }


def run_driver_sim(hours=24, step_minutes=5):
    current_time = datetime.datetime(2025, 6, 7, 6, 0)  # starting at 06:00
    end_time = current_time + datetime.timedelta(hours=hours)

    event_log = []

    print(f"Starting driver availability simulation at {fmt(current_time)}")

    while current_time < end_time:

        for driver in DRIVERS:

            state = driver_state[driver]

            # Driver was BUSY and becomes AVAILABLE now
            if state["status"] == "UNAVAILABLE" and state["busy_until"] <= current_time:
                event_log.append(create_available_event(current_time, driver))
                driver_state[driver] = {
                    "status": "AVAILABLE",
                    "busy_until": None,
                    "current_route": None
                }

        for driver in DRIVERS:

            state = driver_state[driver]

            if state["status"] == "AVAILABLE":

                # 30% chance a free driver takes a route
                if random.random() < 0.30:
                    route = random.choice(ROUTES)
                    duration = random.randint(10, 45)  # mins

                    event_log.append(create_unavailable_event(current_time, driver, route, duration))

                    driver_state[driver] = {
                        "status": "UNAVAILABLE",
                        "busy_until": current_time + datetime.timedelta(minutes=duration),
                        "current_route": route
                    }

        current_time += datetime.timedelta(minutes=step_minutes)


    with open("driver_availability_log.json", "w") as f:
        json.dump(event_log, f, indent=4)

    print(f"Simulation complete. {len(event_log)} events saved to driver_availability_log.json")



if __name__ == "__main__":
    run_driver_sim()
