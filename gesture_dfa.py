from dfa_minimiser import DFA

class GestureDFA(DFA):
    def __init__(self):
        states = ["IDLE", "READY", "MOVEMENT", "CLICK", "DRAG", "COOL"]
        alphabet = ["hand_present", "hand_absent", "palm", "two_fingers", "fist", "move", "stable", "cooldown_end"]
        
        # IDLE: No Hand
        # READY: Hand Detected
        # MOVEMENT: Movement Mode (Open Palm)
        # CLICK: Click Mode (Two Fingers)
        # DRAG: Drag Mode (Fist)
        # COOL: Cooldown after action
        
        transitions = {
            "IDLE": {
                "hand_present": "READY",
                "hand_absent": "IDLE"
            },
            "READY": {
                "hand_absent": "IDLE",
                "palm": "MOVEMENT",
                "two_fingers": "CLICK",
                "fist": "DRAG",
                "stable": "READY"
            },
            "MOVEMENT": {
                "hand_absent": "IDLE",
                "move": "MOVEMENT",
                "stable": "READY",
                "two_fingers": "CLICK",
                "fist": "DRAG"
            },
            "CLICK": {
                "hand_absent": "IDLE",
                "hand_present": "COOL"
            },
            "DRAG": {
                "hand_absent": "IDLE",
                "palm": "MOVEMENT",
                "stable": "DRAG"
            },
            "COOL": {
                "cooldown_end": "READY",
                "hand_absent": "IDLE"
            }
        }
        
        initial_state = "IDLE"
        final_states = ["CLICK", "DRAG"]
        
        super().__init__(states, alphabet, transitions, initial_state, final_states)
        self.locked = False

    def update_from_gestures(self, hand_present, fingers, coords_delta, gesture_type=None):
        """
        Map sensor data to DFA symbols and update state
        """
        symbol = None
        
        if not hand_present:
            symbol = "hand_absent"
        else:
            n_fingers = sum(fingers)
            
            # Gesture mapping based on description
            if n_fingers == 5:
                symbol = "palm"
            elif n_fingers == 2:
                symbol = "two_fingers"
            elif n_fingers == 0:
                symbol = "fist"
            elif abs(coords_delta[0]) > 15 or abs(coords_delta[1]) > 15:
                symbol = "move"
            else:
                symbol = "stable"
                if self.current_state == "IDLE":
                    symbol = "hand_present"
        
        if symbol:
            target = self.transition(symbol)
            return target
        return self.current_state

    def force_state(self, state):
        if state in self.states:
            self.current_state = state
            return True
        return False
