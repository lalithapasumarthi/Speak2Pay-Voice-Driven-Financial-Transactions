from payment_flow import PaymentFlow
#from random_sentence import RandomSentenceGenerator
from listen import VoiceInteraction
from authenticate import VoiceAuthDB
from payment_processing import PaymentProcessor
from face_auth_manager import FaceAuthManager
import atexit
import time

auth_sent=""
payer_account_no = ""
payer_name = ""

def listen_for_wake_word(voice_interaction, wake_phrase="speak to pay"):
    """
    Continuously listen for the wake phrase
    Returns True when the wake phrase is detected
    """
    print(f"Waiting for wake phrase: '{wake_phrase}'")
    
    # Loop until wake phrase is detected
    while True:
        try:
            # Use the new silent wake phrase detection method
            if voice_interaction.listen_for_wake_phrase(wake_phrase):
                print(f"Wake phrase detected!")
                return True
                
            # Small delay to prevent excessive CPU usage
            time.sleep(0.1)
            
        except Exception as e:
            print(f"Error while listening for wake phrase: {e}")
            time.sleep(1)  # Wait a bit before trying again

def start_payment_flow(face_manager):
    """Run the main payment flow process"""
    voice_interaction = VoiceInteraction()
    authenticator = VoiceAuthDB()
    payment_processor = PaymentProcessor()
    
    voice_interaction.speak("Welcome to speak2pay with dual authentication")
    
    # Check for initial face detection
    face_status = face_manager.get_current_face()
    if not face_status:
        print("No face detected during startup")
        voice_interaction.speak("Please look at the camera for face verification")
        # Wait for a face to be detected
        wait_attempts = 0
        while not face_status and wait_attempts < 5:
            time.sleep(1)
            face_status = face_manager.get_current_face()
            wait_attempts += 1
        
        if not face_status:
            voice_interaction.speak("No face detected. Please try again.")
            return
    
    voice_interaction.speak("to check balance say check balance or else say proceed to payment")
    check_balance=voice_interaction.listen()
    payer_name, payer_account_no = authenticator.identify(voice_interaction.audio_file)
    if(not payer_name):
        voice_interaction.speak("User not found please register.")
        return 
    
    print(f"Voice identified user: {payer_name}")
    
    # Set the expected user for face authentication
    face_manager.set_expected_user(payer_name)
    
    # Wait briefly for face verification
    time.sleep(1)
    
    # Check if face matches voice-authenticated user
    face_status = face_manager.get_current_face()
    if not face_status:
        voice_interaction.speak("No face detected. Please look at the camera and try again.")
        return
    elif face_status["status"] == "Spoofed":
        voice_interaction.speak("Security alert! Potential fraud detected. Session terminated.")
        print(f"SECURITY ALERT: Spoofed face detected during authentication!")
        return
    elif face_status["name"] != payer_name:
        voice_interaction.speak(f"Face verification failed. Your face doesn't match your voice. Session terminated.")
        print(f"Authentication failed: Voice user ({payer_name}) does not match face user ({face_status['name']})")
        return
    
    # If we get here, both face and voice authentication passed
    print(f"Dual authentication successful: {payer_name}")
    
    if("balance" in check_balance):
        balance=payment_processor.get_balance(payer_account_no)
        voice_interaction.speak(f"{payer_name} your account current balance is {balance} rupees")
        return
    voice_interaction.speak(f"{payer_name} welcome, Go ahead with your payment.")

    # Start the payment flow with face authentication
    payment_flow = PaymentFlow(payer_account_no, payer_name, face_manager)
    
    # Begin the payment process
    success = payment_flow.start_payment_flow()

    if success:
        print("Payment completed successfully.")
    else:
        print("Payment was unsuccessful.")

def main():
    # Initialize face authentication
    print("Starting face authentication system...")
    face_manager = FaceAuthManager()
    face_manager.start_monitoring()
    
    # Register cleanup function to ensure webcam is released
    atexit.register(face_manager.stop_monitoring)
    
    # Allow time for camera to initialize
    time.sleep(2)
    print("Face authentication system started")
    
    # Initialize voice interaction for wake word detection
    voice_interaction = VoiceInteraction()
    
    # Initial instruction
    voice_interaction.speak("System ready. Say 'speak to pay' to begin.")
    
    # Main application loop - continuously listen for wake word
    while True:
        try:
            # Listen for wake phrase "speak to pay" silently
            if listen_for_wake_word(voice_interaction):
                voice_interaction.speak("Starting payment flow.")
                
                # Start the main payment flow
                start_payment_flow(face_manager)
                
                # After payment flow completes, say the system is ready again
                voice_interaction.speak("Payment flow completed. Say 'speak to pay' to start again.")
        
        except KeyboardInterrupt:
            print("Program terminated by user.")
            break
            
        except Exception as e:
            print(f"Error in main loop: {e}")
            time.sleep(1)

if __name__ == "__main__":
    main()
