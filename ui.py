import sys
import time
import numpy as np
import cv2
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QGroupBox, QLineEdit, QListWidget, 
                             QMessageBox, QFrame)
from PyQt5.QtCore import QTimer, Qt, pyqtSignal, QThread
from PyQt5.QtGui import QImage, QPixmap

from hand_detection import HandDetector
from gesture_dfa import GestureDFA
from dfa_visualizer import DFAVisualizer
from dfa_minimiser import DFA

import pyautogui

class CameraThread(QThread):
    raw_frame = pyqtSignal(np.ndarray)
    processed_data = pyqtSignal(bool, list, tuple, str) # hand_exists, fingers, delta, gesture_type

    def __init__(self):
        super().__init__()
        self.detector = HandDetector()
        self.running = True
        self.last_pos = (0, 0)

    def run(self):
        cap = cv2.VideoCapture(0)
        while self.running:
            success, img = cap.read()
            if success:
                img = self.detector.find_hands(img)
                lm_list = self.detector.find_position(img, draw=False)
                
                hand_exists = len(lm_list) > 0
                fingers = []
                delta = (0, 0)
                gesture_type = None
                
                if hand_exists:
                    fingers = self.detector.fingers_up()
                    curr_pos = (lm_list[8][1], lm_list[8][2]) # Index tip
                    delta = (curr_pos[0] - self.last_pos[0], curr_pos[1] - self.last_pos[1])
                    self.last_pos = curr_pos
                    
                    # Pinch detection (Thumb tip index 4, Index tip index 8)
                    dist, _, _ = self.detector.find_distance(4, 8, img)
                    if dist < 40:
                        gesture_type = "trigger"

                self.raw_frame.emit(img)
                self.processed_data.emit(hand_exists, fingers, delta, gesture_type)
            time.sleep(0.01)
        cap.release()

    def stop(self):
        self.running = False

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ANTIGRAVITY - AI Touchless Control System")
        self.setGeometry(100, 100, 1400, 900)
        self.setStyleSheet("background-color: #ecf0f1;")

        # Initialize core system
        self.dfa = GestureDFA()
        self.visualizer = DFAVisualizer(self.dfa)
        self.minimization_mode = False
        self.fps_start_time = time.time()
        self.fps_counter = 0
        self.current_fps = 0

        self.setup_ui()
        
        # Start Background Thread
        self.camera_thread = CameraThread()
        self.camera_thread.raw_frame.connect(self.update_video)
        self.camera_thread.processed_data.connect(self.update_dfa_and_controls)
        self.camera_thread.start()

    def setup_ui(self):
        main_layout = QHBoxLayout()
        left_panel = QVBoxLayout()
        right_panel = QVBoxLayout()

        # 1. Overlay Display (Top)
        self.header_label = QLabel("ANTIGRAVITY - AI TOUCHLESS CONTROL SYSTEM")
        self.header_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50; padding: 10px; border-bottom: 2px solid #34495e;")
        self.header_label.setAlignment(Qt.AlignCenter)

        # 2. Main Visuals (Video + Graph)
        visuals_layout = QHBoxLayout()
        
        # Video Group
        video_group = QGroupBox("Real-Time Webcam Capture")
        video_layout = QVBoxLayout()
        self.video_label = QLabel()
        self.video_label.setFixedSize(640, 480)
        self.video_label.setStyleSheet("border: 3px solid #34495e; border-radius: 10px;")
        video_layout.addWidget(self.video_label)
        video_group.setLayout(video_layout)

        # Graph Group
        graph_group = QGroupBox("DFA Visualization")
        graph_layout = QVBoxLayout()
        self.graph_canvas = self.visualizer.get_canvas()
        graph_layout.addWidget(self.graph_canvas)
        graph_group.setLayout(graph_layout)

        visuals_layout.addWidget(video_group)
        visuals_layout.addWidget(graph_group)

        # 3. Informational Display (Stats)
        stats_group = QGroupBox("System Information")
        stats_layout = QHBoxLayout()
        
        self.lbl_state = QLabel("Current State: Q0")
        self.lbl_gesture = QLabel("Gesture: None")
        self.lbl_locked = QLabel("Status: UNLOCKED")
        self.lbl_fps = QLabel("FPS: 0")
        self.lbl_min_count = QLabel("Minified States: 0")

        for lbl in [self.lbl_state, self.lbl_gesture, self.lbl_locked, self.lbl_fps, self.lbl_min_count]:
            lbl.setStyleSheet("font-size: 14px; color: #7f8c8d;")
            stats_layout.addWidget(lbl)
        
        stats_group.setLayout(stats_layout)

        # 4. Interactive Editor Control Panel
        control_group = QGroupBox("DFA Interactive Editor")
        control_layout = QHBoxLayout()

        # Editor Buttons
        btn_layout_1 = QVBoxLayout()
        btn_add_state = QPushButton("Add State")
        btn_rem_state = QPushButton("Remove State")
        btn_add_trans = QPushButton("Add Transition")
        btn_layout_1.addWidget(btn_add_state)
        btn_layout_1.addWidget(btn_rem_state)
        btn_layout_1.addWidget(btn_add_trans)

        btn_layout_2 = QVBoxLayout()
        btn_toggle_min = QPushButton("Toggle Minimization View")
        btn_lock = QPushButton("Lock/Unlock System")
        btn_reset = QPushButton("Reset DFA")
        btn_layout_2.addWidget(btn_toggle_min)
        btn_layout_2.addWidget(btn_lock)
        btn_layout_2.addWidget(btn_reset)

        btn_add_state.clicked.connect(self.add_state_dialog)
        btn_rem_state.clicked.connect(self.remove_state_dialog)
        btn_add_trans.clicked.connect(self.add_transition_dialog)
        btn_toggle_min.clicked.connect(self.toggle_minimization)
        btn_lock.clicked.connect(self.toggle_lock_manual)
        btn_reset.clicked.connect(self.reset_dfa)
        
        self.update_table_preview()

        # Transition Table Preview
        self.table_preview = QListWidget()
        self.table_preview.setMaximumWidth(300)

        control_layout.addLayout(btn_layout_1)
        control_layout.addLayout(btn_layout_2)
        control_layout.addWidget(self.table_preview)
        
        control_group.setLayout(control_layout)

        # Combine Panel
        left_panel.addWidget(self.header_label)
        left_panel.addLayout(visuals_layout)
        left_panel.addWidget(stats_group)
        left_panel.addWidget(control_group)

        central_widget = QWidget()
        central_widget.setLayout(left_panel)
        self.setCentralWidget(central_widget)

    def update_video(self, img):
        # Calculate FPS
        self.fps_counter += 1
        elapsed_time = time.time() - self.fps_start_time
        if elapsed_time > 1:
            self.current_fps = self.fps_counter / elapsed_time
            self.fps_counter = 0
            self.fps_start_time = time.time()
            self.lbl_fps.setText(f"FPS: {int(self.current_fps)}")

        # Convert Image to QPixmap
        h, w, ch = img.shape
        bytes_per_line = ch * w
        q_img = QImage(img.data, w, h, bytes_per_line, QImage.Format_BGR888)
        self.video_label.setPixmap(QPixmap.fromImage(q_img).scaled(640, 480, Qt.KeepAspectRatio))

    def update_dfa_and_controls(self, hand_exists, fingers, delta, gesture_type):
        old_state = self.dfa.current_state
        new_state = self.dfa.update_from_gestures(hand_exists, fingers, delta, gesture_type)
        
        # Cursor Movement logic
        if hand_exists and new_state in ["Q1", "Q2", "Q3"]:
            # Landmarks are usually in a 640x480 frame from HandDetector
            # We need to scale them to the screen size
            screen_w, screen_h = pyautogui.size()
            raw_x, raw_y = self.camera_thread.last_pos
            # Mirror X (1 - normalized_x)
            target_x = int((1 - (raw_x / 640.0)) * screen_w)
            target_y = int((raw_y / 480.0) * screen_h)
            
            try:
                pyautogui.moveTo(target_x, target_y, _pause=False)
            except:
                pass

        if new_state != old_state:
            self.lbl_state.setText(f"Current State: {new_state}")
            self.visualizer.draw(new_state)
            
            # Action Mapping
            self.trigger_action(gesture_type, delta)

        gesture_desc = "None"
        if hand_exists:
            if sum(fingers) == 0: gesture_desc = "Fist (Locking)"
            elif sum(fingers) == 5: gesture_desc = "Open Palm (Unlocking)"
            elif gesture_type == "trigger": gesture_desc = "Pinch (Clicking)"
            elif abs(delta[0]) > 40 and delta[0] > 0: gesture_desc = "Swipe Right"
            elif abs(delta[0]) > 40 and delta[0] < 0: gesture_desc = "Swipe Left"
            elif fingers == [0, 1, 1, 0, 0]: gesture_desc = "Scroll Mode"
        
        self.lbl_gesture.setText(f"Gesture: {gesture_desc}")
        self.lbl_locked.setText(f"Status: {'LOCKED' if self.dfa.locked else 'UNLOCKED'}")

    def trigger_action(self, gesture_type, delta):
        # Mocking PyAutoGUI actions
        try:
            if gesture_type == "trigger":
                pyautogui.click()
            elif abs(delta[0]) > 40 and delta[0] > 0:
                pyautogui.press('right')
            elif abs(delta[0]) > 40 and delta[0] < 0:
                pyautogui.press('left')
        except:
            pass # Ignore PyAutoGUI errors in demo environment

    def add_state_dialog(self):
        from PyQt5.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, 'Add State', 'Enter state name:')
        if ok and text:
            if text not in self.dfa.states:
                self.dfa.states.append(text)
                self.visualizer.pos = {} # Recalculate layout
                self.visualizer.draw()
                self.update_table_preview()
            else:
                QMessageBox.warning(self, "Warning", "State already exists!")

    def remove_state_dialog(self):
        from PyQt5.QtWidgets import QInputDialog
        state, ok = QInputDialog.getItem(self, "Remove State", "Select State:", self.dfa.states, 0, False)
        if ok and state:
            if state in ["Q0", "COOL"]: # Protected states
                QMessageBox.warning(self, "Warning", "Cannot remove core system state.")
                return
            self.dfa.states.remove(state)
            if state in self.dfa.transitions:
                del self.dfa.transitions[state]
            # Clean up transitions pointing to this state
            for src, trans in self.dfa.transitions.items():
                keys_to_del = [sym for sym, dest in trans.items() if dest == state]
                for k in keys_to_del: del trans[k]
            
            self.visualizer.pos = {}
            self.visualizer.draw()
            self.update_table_preview()

    def add_transition_dialog(self):
        from PyQt5.QtWidgets import QInputDialog
        src, ok1 = QInputDialog.getItem(self, "Source State", "From:", self.dfa.states, 0, False)
        if not ok1: return
        sym, ok2 = QInputDialog.getItem(self, "Input Symbol", "Symbol:", self.dfa.alphabet, 0, False)
        if not ok2: return
        dest, ok3 = QInputDialog.getItem(self, "Target State", "To:", self.dfa.states, 0, False)
        if not ok3: return
        
        if src not in self.dfa.transitions:
            self.dfa.transitions[src] = {}
        self.dfa.transitions[src][sym] = dest
        self.visualizer.draw()
        self.update_table_preview()

    def update_table_preview(self):
        self.table_preview.clear()
        for src, trans in self.dfa.transitions.items():
            for sym, dest in trans.items():
                self.table_preview.addItem(f"{src} --({sym})--> {dest}")

    def toggle_lock_manual(self):
        self.dfa.locked = not self.dfa.locked
        self.lbl_locked.setText(f"Status: {'LOCKED' if self.dfa.locked else 'UNLOCKED'}")

    def toggle_minimization(self):
        self.minimization_mode = not self.minimization_mode
        if self.minimization_mode:
            min_dfa, steps, mapping = self.dfa.minimize()
            self.lbl_min_count.setText(f"Minified States: {len(min_dfa.states)}")
            # For demo, we swap the visualizer temp
            self.visualizer.dfa = min_dfa
            self.visualizer.pos = {} # Reset layout for merged view
        else:
            self.visualizer.dfa = self.dfa
            self.visualizer.pos = {}
        self.visualizer.draw()

    def reset_dfa(self):
        self.dfa = GestureDFA()
        self.visualizer.dfa = self.dfa
        self.visualizer.pos = {}
        self.visualizer.draw()
        self.update_table_preview()
        QMessageBox.information(self, "Reset", "DFA restored to system default.")

    def closeEvent(self, event):
        self.camera_thread.stop()
        self.camera_thread.wait()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
