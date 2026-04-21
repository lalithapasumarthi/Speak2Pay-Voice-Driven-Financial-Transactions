from listen import VoiceInteraction
from llm_handler import LLMHandler
from authenticate import VoiceAuthDB
from payment_processing import PaymentProcessor
import random
import os
class PaymentFlow:
    """Handles the full payment flow, including LLM retrieval, authentication, and confirmation."""

    def __init__(self, payer_acc_no, payer_acc_name, face_manager=None, db_url="mongodb://localhost:27017/"):
        self.payer_account_no = payer_acc_no
        self.payer_name = payer_acc_name
        self.voice_interaction = VoiceInteraction()
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise ValueError("GROQ_API_KEY is not set. Please add it to your environment.")
        self.llm_handler = LLMHandler(api_key=api_key)
        self.authenticator = VoiceAuthDB()
        self.payment_processor = PaymentProcessor(db_url=db_url)
        self.face_manager = face_manager

    def verify_dual_auth(self):
        """Verify both face and voice match"""
        # Check if face_manager is available
        if not self.face_manager:
            print("Face authentication not available, proceeding with voice only")
            return True
            
        # Get current face status
        face_status = self.face_manager.get_current_face()
        if not face_status:
            print("No face detected during verification")
            self.voice_interaction.speak("No face detected. Please look at the camera and try again.")
            return False
            
        # Check if the face is spoofed (anti-spoofing)
        if face_status["status"] == "Spoofed":
            print(f"SECURITY ALERT: Spoofed face detected! Status: {face_status}")
            self.voice_interaction.speak("Security alert! Potential fraud detected. Transaction cancelled.")
            return False
            
        # Check if the detected face matches the authenticated user
        if face_status["name"] != self.payer_name:
            print(f"Face mismatch! Expected: {self.payer_name}, Detected: {face_status['name']}")
            self.voice_interaction.speak(f"Face verification failed. Detected user does not match authenticated voice. Transaction cancelled.")
            return False
            
        # All checks passed
        print(f"Dual authentication successful: {self.payer_name}")
        return True

    def start_payment_flow(self):
        """Main method to start the payment flow process."""

        # Step 1: Listen to user instruction
        user_input = self.voice_interaction.listen()
        audio_path = self.voice_interaction.audio_file
        
        # Check for dual authentication
        if not self.verify_dual_auth():
            return False
        
        if not self.authenticator.authenticate(self.payer_name, audio_path):
            self.voice_interaction.speak("Voice doesn't match the authenticated user. Transaction cancelled.")
            return False
            
        # Step 2: Process instruction with LLM
        llm_result = self.llm_handler.process_instruction(user_input)
        
        # Additional face check after processing
        if not self.verify_dual_auth():
            return False
        
        # Step 3: Handle LLM result and prompt for missing information
        if llm_result:
            payee = llm_result.get('payee')
            amount = llm_result.get('amount')

            if not payee or not amount:
                self.voice_interaction.speak("Sorry, I couldn't detect the full details. Please specify the payee and amount.")
                return self.start_payment_flow()  # Restart listening if missing information

            # Check if payee exists in database
            if not self.payment_processor.is_payee_exists(payee):
                self.voice_interaction.speak(f"Payee {payee} not found in our records. Please try again.")
                return self.start_payment_flow()  # Restart if payee not found

            # Step 5: Confirm payment details with the user
            if self.confirm_payment(payee, amount, 0):
                # Final face check before completing payment
                if not self.verify_dual_auth():
                    return False
                print("confirmation started")
                # Step 6: Process payment if confirmed
                if self.payment_processor.update_transaction(self.payer_account_no, payee, amount):
                    print("speaking payment confirming")
                    self.voice_interaction.speak(f"Payment of {amount} rupees made to {payee}.")
                    balance = self.payment_processor.get_balance(self.payer_account_no)
                    self.voice_interaction.speak(f"Your current balance is {balance} rupees.")
                    return True
                else:
                    self.voice_interaction.speak("Payment failed due to insufficient balance.")
                    return False
            else:
                self.voice_interaction.speak("Payment cancelled.")
                return False
        else:
            self.voice_interaction.speak("Sorry, I was unable to process your request.")
            return False

    def authenticate_user(self):
        """Authenticate the user with voice."""
        audio_path = self.voice_interaction.audio_file  # Get the path to the latest recorded audio file
        return self.authenticator.authenticate(self.payer_name, audio_path)
        
    def generate_otp(self, length=3):
        """Generate a numeric OTP of a specified length."""
        otp_digits = [str(random.randint(1, 9)) for _ in range(3)]  # Generate three random digits as strings
        otp = (''.join(otp_digits * 2))  # Repeat the three digits to create a 6-digit number
        spaced_otp = '   '.join(otp_digits * 2)  # Space out the repeated digits
        return spaced_otp, otp
        
    def confirm_payment(self, payee, amount, i):
        """Confirm payment details with the user before proceeding."""
        # Retrieve and announce the payer's balance
        audio_path = self.voice_interaction.audio_file
        
        # Check for dual authentication before OTP
        if not self.verify_dual_auth():
            return False
        
        # Confirm payment with OTP
        otp, int_otp = self.generate_otp()
        self.voice_interaction.speak(f"To confirm the payment of {amount} rupees to {payee} Please repeat the otp after me {otp} I Repeat {otp}")
        user_otp = self.voice_interaction.listen()
        
        # Check face authentication before finalizing
        if not self.verify_dual_auth():
            self.voice_interaction.speak("Face verification failed during OTP confirmation. Transaction cancelled.")
            return False
        
        print(user_otp, "OTP")
        if self.authenticator.authenticate(self.payer_name, audio_path) and (user_otp == int_otp):
            self.voice_interaction.speak("User and OTP verified successfully")
            print("GOOD GOOD GOOD")
            return True
        else:
            if(i >= 3):
                self.voice_interaction.speak(f"Confirmation failed the payment of {amount} rupees to {payee} cancelled.")
                return False
            self.voice_interaction.speak("User and OTP verification failed retry the confirmation ")
            return self.confirm_payment(payee, amount, i+1)  # Retry confirmation
