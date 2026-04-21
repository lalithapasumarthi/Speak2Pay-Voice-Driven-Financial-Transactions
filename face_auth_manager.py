import threading
import time
from customlib import FaceVerifier

class FaceAuthManager:
    def __init__(self, db_path="database"):
        self.face_verifier = FaceVerifier(db_path)
        self.is_running = False
        self.auth_thread = None
        self.current_user = None
        self.is_authenticated = False
        self.last_status = None
        self.lock = threading.Lock()
    
    def start_monitoring(self):
        """Start face monitoring in a separate thread"""
        if self.auth_thread and self.is_running:
            return  # Already running
            
        self.is_running = True
        self.auth_thread = threading.Thread(target=self._monitor_face)
        self.auth_thread.daemon = True  # Thread will exit when main program exits
        self.auth_thread.start()
    
    def _monitor_face(self):
        """Background thread function to continuously monitor face"""
        while self.is_running:
            status = self.face_verifier.get_face_status()
            if status:
                # Print face verification details for debugging
                print(f"Face detected: {status['name']}, Status: {status['status']}")
                
                with self.lock:
                    self.last_status = status
                    if self.current_user and status["name"] == self.current_user and status["status"] == "Real":
                        self.is_authenticated = True
                        print(f"Face authenticated: {self.current_user}")
                    else:
                        if self.current_user and status["name"] != self.current_user:
                            print(f"Face mismatch: Expected {self.current_user}, Got {status['name']}")
                        if status["status"] == "Spoofed":
                            print("WARNING: Potential spoofed face detected!")
                        self.is_authenticated = False
            time.sleep(0.1)  # Small sleep to prevent CPU overuse
    
    def set_expected_user(self, username):
        """Set the user we expect to see"""
        print(f"Setting expected face user to: {username}")
        with self.lock:
            self.current_user = username
            self.is_authenticated = False
    
    def check_authentication(self):
        """Check if the current face matches the expected user"""
        with self.lock:
            return self.is_authenticated
    
    def get_current_face(self):
        """Get the most recently detected face info"""
        with self.lock:
            return self.last_status
    
    def stop_monitoring(self):
        """Stop the face monitoring thread"""
        self.is_running = False
        if self.auth_thread:
            self.auth_thread.join(timeout=1.0)
        self.face_verifier.close() 