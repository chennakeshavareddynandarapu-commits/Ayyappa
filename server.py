import eventlet
import socketio
from flask import Flask, render_template
from gesture_dfa import GestureDFA
import pyautogui

# eventlet for high-concurrency
socketio_server = socketio.Server(cors_allowed_origins='*')
app = Flask(__name__)
app.config['SECRET_KEY'] = 'antigravity_secret'

# DFA instance
gesture_dfa = GestureDFA()
SCREEN_W, SCREEN_H = pyautogui.size()

@app.route('/')
def index():
    return render_template('index.html')

def get_minimization_details(current_state):
    min_dfa, steps, mapping = gesture_dfa.minimize()
    
    # Identify my equivalence group
    my_group_name = mapping.get(current_state, "+")
    my_group_states = my_group_name.split("+")
    
    # Logic: If any state in my group is a "Movement-enabled" state, 
    # then the entire equivalence group inherits cursor control permission.
    movement_states = {"READY", "MOVEMENT", "CLICK", "DRAG"}
    cursor_permission = any(s in movement_states for s in my_group_states)
    
    definition = (
        f"DECISION LOGIC: {current_state} is merged into group {{{', '.join(my_group_states)}}}. "
        f"Since group contains {'Movement' if cursor_permission else 'No Movement'} states, "
        f"Cursor Control is {'ENABLED' if cursor_permission else 'DISABLED'}."
    )
    
    return {
        "min_states": min_dfa.states,
        "steps": [list(s) for s in steps],
        "mapping": mapping,
        "definition": definition,
        "cursor_permission": cursor_permission
    }

@socketio_server.on('connect')
def connect(sid, environ):
    print('Client connected:', sid)

@socketio_server.on('hand_data')
def handle_hand_data(sid, data):
    present = data.get('present', False)
    fingers = data.get('fingers', [0,0,0,0,0])
    delta = data.get('delta', [0,0])
    gesture_type = data.get('gesture', None)

    # Update DFA
    old_state = gesture_dfa.current_state
    new_state = gesture_dfa.update_from_gestures(present, fingers, delta, gesture_type)

    # DFA Minimization Driven Cursor Control
    min_info = get_minimization_details(new_state)
    cursor_allowed = min_info["cursor_permission"] and present

    if cursor_allowed:
        abs_coords = data.get('coords', None) # [x, y] normalized 0-1
        if abs_coords:
            # Scale coordinates and mirror X for natural feel
            target_x = (1 - abs_coords[0]) * SCREEN_W
            target_y = abs_coords[1] * SCREEN_H
            try:
                # Use move() or moveTo() with zero duration for snap
                pyautogui.moveTo(int(target_x), int(target_y), _pause=False)
            except Exception as e:
                print(f"Cursor Error: {e}")

    # Actions
    if new_state != old_state:
        if new_state == "CLICK":
            try:
                pyautogui.click()
            except: pass
        elif new_state == "DRAG":
            try:
                pyautogui.mouseDown()
            except: pass
        elif old_state == "DRAG" and new_state != "DRAG":
            try:
                pyautogui.mouseUp()
            except: pass

    # Feed status back for UI
    socketio_server.emit('system_status', {
        'state': new_state,
        'locked': gesture_dfa.locked,
        'gesture': gesture_type or "None",
        'transitions': gesture_dfa.transitions,
        'min_info': min_info
    }, to=sid)

if __name__ == '__main__':
    # Wrap Flask app with socketio's WSGI middleware
    app = socketio.Middleware(socketio_server, app)
    # Run server
    eventlet.wsgi.server(eventlet.listen(('0.0.0.0', 5000)), app)
