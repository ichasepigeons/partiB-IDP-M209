from enum import Enum, auto


class Mission(Enum):
    GO_TO_PICKUP = auto()
    PICK_UP = auto()
    GO_TO_DROPOFF = auto()
    DROP_OFF = auto()


class Motion(Enum):
    FOLLOW_LINE = auto()
    TURNING = auto()
    LEAVE_JUNCTION = auto()
    STOPPED = auto()


class Robot:
    def __init__(self):
        self.mission = Mission.GO_TO_PICKUP
        self.motion = Motion.FOLLOW_LINE

        self.route = ["STRAIGHT", "LEFT"]
        self.route_index = 0

        self.detector = JunctionDetector()

        self.turn_direction = None

    def set_route(self, route):
        self.route = route
        self.route_index = 0

    def update(self, left, right, side):

        # 1. Process current motion
        if self.motion == Motion.TURNING:
            self.execute_turn()

            if self.turn_finished():
                self.motion = Motion.LEAVE_JUNCTION
            return

        if self.motion == Motion.LEAVE_JUNCTION:
            self.follow_line(left, right)

            if self.junction_cleared():
                self.motion = Motion.FOLLOW_LINE
            return

        if self.motion == Motion.STOPPED:
            self.stop_motors()
            return

        # 2. Detect junction
        junction = self.detector.update(side)

        if junction:
            self.handle_junction()
            return

        # 3. Normal line following
        self.follow_line(left, right)

    def handle_junction(self):

        if self.route_index >= len(self.route):
            return

        action = self.route[self.route_index]
        self.route_index += 1

        if action == "STRAIGHT":
            self.motion = Motion.LEAVE_JUNCTION

        elif action in ("LEFT", "RIGHT"):
            self.turn_direction = action
            self.motion = Motion.TURNING