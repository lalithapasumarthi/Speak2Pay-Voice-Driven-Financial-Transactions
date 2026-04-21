import cv2
from deepface import DeepFace
import time

class FaceVerifier:
    def __init__(self, db_path="database"):
        """
        Initialize the face verifier.
        
        Args:
            db_path (str): Path to the folder containing known faces.
        """
        self.db_path = db_path
        self.cap = cv2.VideoCapture(0)  # Initialize webcam
        self.last_check_time = 0
        self.check_interval = 3  # Seconds

    def get_face_status(self):
        """
        Checks for the main face every 3 seconds.
        
        Returns:
            dict: {"name": str, "status": "Real" or "Spoofed"} or None if no face detected.
        """
        ret, frame = self.cap.read()
        if not ret:
            return None

        current_time = time.time()
        if current_time - self.last_check_time < self.check_interval:
            return None  # Not time to check yet

        self.last_check_time = current_time  # Update last check time

        try:
            # Detect faces
            faces = DeepFace.extract_faces(
                frame,
                detector_backend="opencv",
                enforce_detection=False,
                anti_spoofing=True
            )

            if not faces:
                return None

            # Get the largest face (main face)
            main_face = max(
                faces,
                key=lambda f: f["facial_area"]["w"] * f["facial_area"]["h"]
            )

            if main_face["confidence"] < 0.9:
                return None  # Low confidence, skip

            # Check if real or spoofed
            is_real = main_face.get("is_real", True)

            # Recognize face
            try:
                recognition = DeepFace.find(
                    frame[
                        main_face["facial_area"]["y"] : main_face["facial_area"]["y"] + main_face["facial_area"]["h"],
                        main_face["facial_area"]["x"] : main_face["facial_area"]["x"] + main_face["facial_area"]["w"]
                    ],
                    db_path=self.db_path,
                    enforce_detection=False
                )
                name = (
                    recognition[0]["identity"].iloc[0].split("/")[-1].split(".")[0]
                    if recognition and not recognition[0].empty
                    else "Unknown"
                )
            except:
                name = "Unknown"

            return {"name": name, "status": "Real" if is_real else "Spoofed"}

        except Exception:
            return None

    def close(self):
        """Release the webcam."""
        self.cap.release()