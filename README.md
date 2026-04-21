# Speak2Pay: Voice-Driven Financial Transactions

Speak2Pay is a voice-first payment system built to improve accessibility for visually impaired users.  
It combines automatic speech recognition, speaker verification, face anti-spoofing checks, and OTP confirmation to perform secure, hands-free financial transactions.

## Highlights

- Voice-driven payment flow with wake phrase: `speak to pay`
- Dual biometric authentication (voice + face)
- Voice-based OTP confirmation for transaction approval
- Real-time balance checks and transaction updates
- Multilingual-friendly speech interface (via speech recognition + TTS stack)
- Modular architecture across NLP, authentication, and payment components

## Tech Stack

- **Backend / Core:** Python
- **Voice:** `SpeechRecognition`, `gTTS`, `pyannote.audio` (SpeechBrain embedding model)
- **Face Verification:** `DeepFace`, OpenCV anti-spoofing pipeline
- **Databases:** MongoDB (accounts/transactions), MySQL (encrypted voice embeddings)
- **UI:** Streamlit and Gradio variants
- **Security:** Fernet encryption for biometric/account data at rest

## Project Structure

- `main.py` - CLI-style runtime loop with wake-word flow
- `streamlit_app.py` - Streamlit app for payment flow
- `register_streamlit.py` - User onboarding (account + voice + face capture)
- `payment_flow.py` - End-to-end payment orchestration with OTP
- `authenticate.py` - Voice embedding authentication and identification
- `payment_processing.py` - Balance checks and transaction updates
- `face_auth_manager.py`, `customlib.py` - Live face monitoring and anti-spoofing
- `llm_handler.py` - Parses payment intent (payee + amount)

## Environment Variables

Create a `.env` file (see `.env.example`):

- `GROQ_API_KEY` - API key for LLM instruction parsing
- `MONGODB_URL` - MongoDB connection URL
- `MYSQL_URL` - MySQL connection URL for biometric embedding storage

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Ensure local services are running:
   - MongoDB
   - MySQL (with database named `biometric`)
4. Copy `.env.example` to `.env` and fill values.

## Run

- Main application:

  ```bash
  python main.py
  ```

- Streamlit payment app:

  ```bash
  streamlit run streamlit_app.py
  ```

- Streamlit registration app:

  ```bash
  streamlit run register_streamlit.py
  ```

## Notes

- Do **not** commit `.env`, `myenv/`, `encryption.key`, or local captured biometric/audio files.
- This project is a capstone prototype and should be hardened further before production use.
