import cv2
from deepface import DeepFace

# Initialize webcam
cap = cv2.VideoCapture(0)
db_path = "database"

while True:
    ret, frame = cap.read()
    if not ret:
        break

    try:
        # Detect all faces
        faces = DeepFace.extract_faces(
            frame, 
            detector_backend="opencv", 
            enforce_detection=False,
            anti_spoofing=True
        )
        
        if not faces:
            continue

        # Find the largest face (main face)
        main_face = max(
            faces, 
            key=lambda f: f["facial_area"]["w"] * f["facial_area"]["h"]
        )

        # Skip if confidence is too low
        if main_face["confidence"] < 0.9:
            continue

        # Extract face info
        x, y, w, h = (
            main_face["facial_area"]["x"],
            main_face["facial_area"]["y"],
            main_face["facial_area"]["w"],
            main_face["facial_area"]["h"],
        )
        face_img = frame[y:y+h, x:x+w]
        is_real = main_face.get("is_real", True)  # Default to True if no anti-spoofing result

        # Recognize face (compare with database)
        try:
            recognition = DeepFace.find(face_img, db_path=db_path, enforce_detection=False)
            if recognition and not recognition[0].empty:
                name = recognition[0]["identity"].iloc[0].split("/")[-1].split(".")[0]
            else:
                name = "Unknown"
        except:
            name = "Unknown"

        # Print results
        print(f"Name: {name}, Status: {'Real' if is_real else 'Spoofed'}")

        # Draw bounding box (Green = Real, Red = Spoofed)
        color = (0, 255, 0) if is_real else (0, 0, 255)
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(
            frame, 
            f"{name} ({'Real' if is_real else 'Fake'})", 
            (x, y - 10), 
            cv2.FONT_HERSHEY_SIMPLEX, 
            0.5, 
            color, 
            2
        )

    except Exception as e:
        print(f"Error: {e}")

    # Display the frame
    cv2.imshow("Face Recognition", frame)

    # Exit on 'ESC'
    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()