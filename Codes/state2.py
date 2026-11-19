from enum import Enum, auto


class Mission(Enum):
    GO_TO_PICKUP = auto()
    PICK_UP = auto()
    GO_TO_DROPOFF = auto()
    DROP_OFF = auto()


class Motion(Enum):
    FOLLOW_LINE = auto()
    TURNING = auto()
    STOPPED = auto()

class JunctionDetector:
    def __init__(self, ls, rs):
        self.ls = ls
        self.rs = rs
        self.junction_no = 0
        self.junction_type = None

    def detect_junction(self):
        dif = self.ls-self.rs
        if dif == 0:
            if self.ls == 1:
                self.junction_type = "CROSS"
            else:
                return False
        elif dif == 1:
            self.junction_type = "LEFT"
        else:
            self.junction_type = "RIGHT"
        self.junction_no += 1
        return True

class Robot:
    def __init__(self,fs1, fs2, ls, rs, Lmotor, Rmotor):
        self.mission = Mission.GO_TO_PICKUP
        self.motion = Motion.FOLLOW_LINE

        self.route = ["STRAIGHT", "LEFT", "RIGHT"]
        self.route_index = 0

        self.detector = JunctionDetector(ls,rs)

        self.fs1 = fs1
        self.fs2 = fs2
        self.ls = ls
        self.rs = rs
        self.Lmotor = Lmotor
        self.Rmotor = Rmotor

        self.turn_direction = None

    def set_route(self, route):
        self.route = route
        self.route_index = 0

    def update(self):

        # 1. Process current motion
        if self.motion == Motion.TURNING:
            self.execute_turn()

            if self.turn_finished():
                self.motion = Motion.FOLLOW_LINE
            return

        if self.motion == Motion.STOPPED:
            self.stop_motors()
            return

        # 2. Detect junction
        junction = self.detector.detect_junction()

        if junction:
            self.handle_junction()
            return

        # 3. Normal line following
        self.follow_line(fs1, fs2)

    def handle_junction(self):
        
        action = self.detector.junction_type
        junction_no = self.detector.junction_no

        if action == "CROSS":
            self.motion = Motion.FOLLOW_LINE

        elif action in ("LEFT", "RIGHT"):
            if junction_no == 1:
            self.turn_direction = action
            self.motion = Motion.TURNING

    def execute_turn(self):
        if self.turn_direction == "LEFT":
            self.Lmotor.Reverse()
        elif self.turn_direction == "RIGHT":
            self.Rmotor.Reverse()

    def turn_finished(self):
        if self.fs1 == 1:
            if self.fs2 == 1:
                return True
        return False
    
       