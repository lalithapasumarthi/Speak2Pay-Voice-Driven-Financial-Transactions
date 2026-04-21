import streamlit as st
from payment_flow import PaymentFlow
from listen import VoiceInteraction
from authenticate import VoiceAuthDB
from payment_processing import PaymentProcessor
from face_auth_manager import FaceAuthManager
import atexit
import time

auth_sent = ""
payer_account_no = ""
payer_name = ""

def listen_for_wake_word(voice_interaction, wake_phrase="speak to pay"):
    st.write(f"Waiting for wake phrase: '{wake_phrase}'")
    
    while True:
        try:
            if voice_interaction.listen_for_wake_phrase(wake_phrase):
                st.write("Wake phrase detected!")
                return True
            time.sleep(0.1)
        except Exception as e:
            st.write(f"Error while listening for wake phrase: {e}")
            time.sleep(1)

def start_payment_flow(face_manager):
    voice_interaction = VoiceInteraction()
    authenticator = VoiceAuthDB()
    payment_processor = PaymentProcessor()
    
    st.write("Welcome to speak2pay with dual authentication")
    voice_interaction.speak("Welcome to speak2pay with dual authentication")
    
    face_status = face_manager.get_current_face()
    if not face_status:
        st.write("No face detected during startup")
        voice_interaction.speak("Please look at the camera for face verification")
        wait_attempts = 0
        while not face_status and wait_attempts < 5:
            time.sleep(1)
            face_status = face_manager.get_current_face()
            wait_attempts += 1
        
        if not face_status:
            st.write("No face detected. Please try again.")
            voice_interaction.speak("No face detected. Please try again.")
            return
    
    st.write("To check balance say check balance or else say proceed to payment")
    voice_interaction.speak("to check balance say check balance or else say proceed to payment")
    check_balance = voice_interaction.listen()
    payer_name, payer_account_no = authenticator.identify(voice_interaction.audio_file)
    if not payer_name:
        st.write("User not found please register.")
        voice_interaction.speak("User not found please register.")
        return 
    
    st.write(f"Voice identified user: {payer_name}")
    
    face_manager.set_expected_user(payer_name)
    time.sleep(1)
    
    face_status = face_manager.get_current_face()
    if not face_status:
        st.write("No face detected. Please look at the camera and try again.")
        voice_interaction.speak("No face detected. Please look at the camera and try again.")
        return
    elif face_status["status"] == "Spoofed":
        st.write("Security alert! Potential fraud detected. Session terminated.")
        voice_interaction.speak("Security alert! Potential fraud detected. Session terminated.")
        return
    elif face_status["name"] != payer_name:
        st.write(f"Face verification failed. Your face doesn't match your voice. Session terminated.")
        voice_interaction.speak(f"Face verification failed. Your face doesn't match your voice. Session terminated.")
        return
    
    st.write(f"Dual authentication successful: {payer_name}")
    
    if "balance" in check_balance:
        balance = payment_processor.get_balance(payer_account_no)
        st.write(f"{payer_name} your account current balance is {balance} rupees")
        voice_interaction.speak(f"{payer_name} your account current balance is {balance} rupees")
        return
    
    st.write(f"{payer_name} welcome, Go ahead with your payment.")
    voice_interaction.speak(f"{payer_name} welcome, Go ahead with your payment.")

    payment_flow = PaymentFlow(payer_account_no, payer_name, face_manager)
    success = payment_flow.start_payment_flow()

    if success:
        st.write("Payment completed successfully.")
    else:
        st.write("Payment was unsuccessful.")

def main():
    st.title("Speak2Pay System")
    st.write("Starting face authentication system...")
    face_manager = FaceAuthManager()
    face_manager.start_monitoring()
    atexit.register(face_manager.stop_monitoring)
    time.sleep(2)
    st.write("Face authentication system started")
    
    voice_interaction = VoiceInteraction()
    st.write("System ready. Say 'speak to pay' to begin.")
    voice_interaction.speak("System ready. Say 'speak to pay' to begin.")
    
    while True:
        try:
            if listen_for_wake_word(voice_interaction):
                st.write("Starting payment flow.")
                voice_interaction.speak("Starting payment flow.")
                start_payment_flow(face_manager)
                st.write("Payment flow completed. Say 'speak to pay' to start again.")
                voice_interaction.speak("Payment flow completed. Say 'speak to pay' to start again.")
        
        except KeyboardInterrupt:
            st.write("Program terminated by user.")
            break
            
        except Exception as e:
            st.write(f"Error in main loop: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()