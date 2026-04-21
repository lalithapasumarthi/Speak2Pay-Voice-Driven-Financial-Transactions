import streamlit as st
import cv2
import numpy as np
import os
import torch
from pyannote.audio.pipelines.speaker_verification import PretrainedSpeakerEmbedding
from pyannote.audio import Audio
from sqlalchemy import create_engine, Column, Integer, String, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from cryptography.fernet import Fernet
import json
from pymongo import MongoClient
from datetime import datetime
import speech_recognition as sr
from PIL import Image
from io import BytesIO
import sounddevice as sd
from scipy.io.wavfile import write as write_wav
import time

# Setup MongoDB
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017/")
client = MongoClient(MONGODB_URL)
db = client["speak2pay"]
accounts_collection = db["accounts"]

# Setup SQLAlchemy for MySQL (voice embeddings)
Base = declarative_base()

class BankUser(Base):
    __tablename__ = 'information'
    
    id = Column(Integer, primary_key=True)
    account_name = Column(String(100), nullable=False)
    encrypted_account_no = Column(LargeBinary, nullable=False)
    encrypted_embedding = Column(LargeBinary, nullable=False)

# Initialize encryption
def setup_encryption():
    if os.path.exists('encryption.key'):
        with open('encryption.key', 'rb') as key_file:
            key = key_file.read()
    else:
        key = Fernet.generate_key()
        with open('encryption.key', 'wb') as key_file:
            key_file.write(key)
    
    return Fernet(key)

# Initialize audio processing and embedding model
@st.cache_resource
def load_audio_models():
    embedding_model = PretrainedSpeakerEmbedding(
        "speechbrain/spkrec-ecapa-voxceleb", 
        device=torch.device("cpu")
    )
    audio_processor = Audio(sample_rate=16000, mono="downmix")
    return embedding_model, audio_processor

# Extract embedding from audio file
def extract_embedding(audio_path, embedding_model, audio_processor):
    waveform, sample_rate = audio_processor(audio_path)
    return embedding_model(waveform[None])

# Record audio function using sounddevice for fixed duration
def record_audio(file_path="temp_recording.wav", duration=20, samplerate=16000):
    """Record audio for a fixed duration using sounddevice"""
    st.write(f"Recording for {duration} seconds... Please read the paragraph.")
    
    # Start recording
    recording = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32')
    
    # Create a progress bar
    progress_bar = st.progress(0)
    for i in range(100):
        # Simulate progress
        progress_bar.progress(i + 1)
        # Sleep for a fraction of the recording time
        time.sleep(duration/100)
    
    # Wait for recording to complete
    sd.wait()
    st.write("Recording finished!")
    
    # Save as WAV file
    write_wav(file_path, samplerate, recording)
    
    return file_path

# Function to capture image from webcam
def capture_image():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("Cannot open webcam")
        return None
    
    # Read frame from webcam
    ret, frame = cap.read()
    if not ret:
        st.error("Failed to capture image")
        cap.release()
        return None
    
    # Convert to RGB for PIL
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Release the webcam
    cap.release()
    
    return rgb_frame

# Main registration function
def register_user(name, account_no, account_name, phone_no, dob, email, balance, 
                 audio_path, embedding_model, audio_processor, cipher, face_image):
    
    # 1. Store user info in MongoDB
    # Convert date to string to avoid MongoDB encoding error
    user_data = {
        "name": name,
        "account_no": account_no,
        "account_name": account_name,
        "phone_no": phone_no,
        "dob": dob.strftime("%Y-%m-%d"),  # Convert date to string
        "email": email,
        "balance": float(balance),
        "created_at": datetime.now()
    }
    
    accounts_collection.insert_one(user_data)
    
    # 2. Process voice embedding
    embedding = extract_embedding(audio_path, embedding_model, audio_processor)
    
    # 3. Connect to MySQL and store voice embedding
    mysql_url = os.getenv("MYSQL_URL", "mysql+pymysql://root:password@localhost/biometric")
    engine = create_engine(mysql_url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Encrypt account number and embedding
    encrypted_account_no = cipher.encrypt(account_no.encode())
    embedding_json = json.dumps(embedding.tolist())
    encrypted_embedding = cipher.encrypt(embedding_json.encode())
    
    # Create new bank user record
    bank_user = BankUser(
        account_name=name,
        encrypted_account_no=encrypted_account_no,
        encrypted_embedding=encrypted_embedding
    )
    
    session.add(bank_user)
    session.commit()
    session.close()
    
    # 4. Save face image
    # Create directory if it doesn't exist
    db_path = "database"
    user_dir = os.path.join(db_path, name)
    if not os.path.exists(db_path):
        os.makedirs(db_path)
    if not os.path.exists(user_dir):
        os.makedirs(user_dir)
    
    # Save the face image
    image_path = os.path.join(user_dir, f"{name}.jpg")
    cv2.imwrite(image_path, cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR))
    
    return True

# Streamlit UI
def main():
    st.title("Speak2Pay Registration")
    st.write("Register your account for the Speak2Pay system")
    
    # Form for basic details
    with st.form("registration_form"):
        name = st.text_input("Full Name")
        account_no = st.text_input("Account Number")
        account_name = st.text_input("Account Name")
        phone_no = st.text_input("Phone Number")
        # Use a default date far in the future to avoid issues
        dob = st.date_input("Date of Birth", min_value=datetime(1900, 1, 1), value=datetime(2015, 5, 28))
        email = st.text_input("Email")
        balance = st.number_input("Initial Balance", min_value=0.0, step=100.0)
        
        submit_button = st.form_submit_button("Next")
    
    # Only proceed if form is submitted with valid data
    if submit_button and name and account_no and account_name and phone_no and email:
        st.session_state.form_submitted = True
        st.session_state.user_data = {
            "name": name, 
            "account_no": account_no,
            "account_name": account_name,
            "phone_no": phone_no,
            "dob": dob,
            "email": email,
            "balance": balance
        }
    
    # Voice registration section
    if 'form_submitted' in st.session_state and st.session_state.form_submitted:
        st.header("Voice Registration")
        
        # The paragraph for the user to read
        paragraph = """Please read this paragraph aloud for voice registration. Your voice is unique and helps us confirm your identity. This secure system protects your financial information and ensures only you can access your account."""
        
        st.write("Please read the following paragraph:")
        st.info(paragraph)
        
        if st.button("Record Voice"):
            with st.spinner("Recording in progress..."):
                audio_path = record_audio()
                st.session_state.audio_path = audio_path
                st.success("Voice recorded successfully!")
                st.audio(audio_path)
    
    # Face registration section
    if 'audio_path' in st.session_state:
        st.header("Face Registration")
        st.write("We need to take a picture of your face for authentication.")
        
        if st.button("Capture Face"):
            with st.spinner("Capturing image..."):
                face_image = capture_image()
                if face_image is not None:
                    st.session_state.face_image = face_image
                    st.image(face_image, caption="Captured Image", use_column_width=True)
                    st.success("Face captured successfully!")
    
    # Final registration submission
    if 'face_image' in st.session_state:
        if st.button("Complete Registration"):
            with st.spinner("Processing registration..."):
                # Load models and setup encryption
                embedding_model, audio_processor = load_audio_models()
                cipher = setup_encryption()
                
                # Register the user with all collected data
                success = register_user(
                    st.session_state.user_data["name"],
                    st.session_state.user_data["account_no"],
                    st.session_state.user_data["account_name"],
                    st.session_state.user_data["phone_no"],
                    st.session_state.user_data["dob"],
                    st.session_state.user_data["email"],
                    st.session_state.user_data["balance"],
                    st.session_state.audio_path,
                    embedding_model,
                    audio_processor,
                    cipher,
                    st.session_state.face_image
                )
                
                if success:
                    st.success("Registration completed successfully! You can now use Speak2Pay.")
                    # Clear session state for new registration
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                else:
                    st.error("Registration failed. Please try again.")

if __name__ == "__main__":
    main() 