import torch
from pyannote.audio.pipelines.speaker_verification import PretrainedSpeakerEmbedding
from pyannote.audio import Audio
from sqlalchemy import create_engine, Column, Integer, String, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from cryptography.fernet import Fernet
import numpy as np
import json
import os
from scipy.spatial.distance import cdist

Base = declarative_base()

class BankUser(Base):
    __tablename__ = 'information'
    
    id = Column(Integer, primary_key=True)
    account_name = Column(String(100), nullable=False)
    encrypted_account_no = Column(LargeBinary, nullable=False)
    encrypted_embedding = Column(LargeBinary, nullable=False)

class VoiceAuthDB:
    def __init__(self, db_url=None):
        """Initialize database, encryption, and embedding model"""
        if db_url is None:
            db_url = os.getenv("MYSQL_URL", "mysql+pymysql://root:password@localhost/biometric")
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        # Setup encryption and embedding model
        self.setup_encryption()
        self.embedding_model = PretrainedSpeakerEmbedding("speechbrain/spkrec-ecapa-voxceleb", device=torch.device("cpu"))
        self.audio_processor = Audio(sample_rate=16000, mono="downmix")
    
    def setup_encryption(self):
        """Setup or load encryption keys"""
        if os.path.exists('encryption.key'):
            with open('encryption.key', 'rb') as key_file:
                self.key = key_file.read()
        else:
            self.key = Fernet.generate_key()
            with open('encryption.key', 'wb') as key_file:
                key_file.write(self.key)
        
        self.cipher = Fernet(self.key)
    
    def decrypt_data(self, encrypted_data, is_embedding=False):
        """Decrypt data"""
        decrypted = self.cipher.decrypt(encrypted_data)
        if is_embedding:
            return np.array(json.loads(decrypted))
        return decrypted.decode()
    
    def extract_embedding(self, audio_path):
        """Extract voice embedding from audio file"""
        waveform, sample_rate = self.audio_processor(audio_path)
        return self.embedding_model(waveform[None])
    
    def identify(self, audio_path, threshold=0.8):
        """
        Identify a user from their voice
        Returns (account_name, account_no) or (None, None)
        """
        test_embedding = self.extract_embedding(audio_path)
        
        session = self.Session()
        try:
            users = session.query(BankUser).all()
            min_distance = float('inf')
            identified_user = None
            
            for user in users:
                stored_embedding = self.decrypt_data(user.encrypted_embedding, is_embedding=True)
                distance = cdist(test_embedding, stored_embedding, metric="cosine")[0, 0]
                
                if distance < min_distance:
                    min_distance = distance
                    identified_user = user
            
            if identified_user and min_distance < threshold:
                account_no = self.decrypt_data(identified_user.encrypted_account_no)
                return identified_user.account_name, account_no
            
            return None, None
            
        finally:
            session.close()
    
    def authenticate(self, account_name, audio_path, threshold=0.8):
        """
        Authenticate a specific user
        Returns True if authenticated, False otherwise
        """
        test_embedding = self.extract_embedding(audio_path)
        
        session = self.Session()
        try:
            user = session.query(BankUser).filter_by(account_name=account_name).first()
            if not user:
                return False
            
            stored_embedding = self.decrypt_data(user.encrypted_embedding, is_embedding=True)
            distance = cdist(test_embedding, stored_embedding, metric="cosine")[0, 0]
            
            return distance < threshold
            
        finally:
            session.close()
