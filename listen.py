import os
import speech_recognition as sr

class VoiceInteraction:
    """Handles voice interactions, including text-to-speech and listening."""

    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.audio_file = "recorded_audio.wav"

    def speak(self, text):
        """Convert text to speech using gTTS and play it on macOS."""
        from gtts import gTTS
        tts = gTTS(text=text, lang='en', slow=False)
        tts.save("output.mp3")
        os.system("afplay output.mp3")  # Using afplay to play the MP3 on macOS

    def listen(self, short_response=False):
        """Listen to the user's voice, save it in a .wav file, and return the recognized text."""
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

            try:
                if short_response:
                    self.speak("Please speak now")
                    audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=1.5)
                else:
                    self.speak("Please speak now")
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)

                # Save the audio to a .wav file, overwriting if it exists
                if os.path.exists(self.audio_file):
                    os.remove(self.audio_file)
                with open(self.audio_file, "wb") as f:
                    f.write(audio.get_wav_data())

                result = self.recognizer.recognize_google(audio).lower()
                print(result)
                return result

            except sr.UnknownValueError:
                self.speak("Sorry, I didn't catch that. Could you repeat?")
                return self.listen(short_response=True) if short_response else self.listen()
            except sr.RequestError:
                self.speak("Sorry, I'm having trouble connecting to the speech service.")
                return None
            except sr.WaitTimeoutError:
                self.speak("I didn't hear anything. Please try again.")
                return self.listen(short_response=True) if short_response else self.listen()

    def listen_for_wake_phrase(self, wake_phrase="speak to pay"):
        """
        Silently listen for a specific wake phrase without speaking on errors.
        Returns True when the wake phrase is detected, False on errors.
        """
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

            try:
                print("Listening for wake phrase...")
                # Short timeout and phrase time for better responsiveness
                audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=2)

                # Save the audio for potential future use
                if os.path.exists(self.audio_file):
                    os.remove(self.audio_file)
                with open(self.audio_file, "wb") as f:
                    f.write(audio.get_wav_data())

                # Attempt to recognize the speech
                result = self.recognizer.recognize_google(audio).lower()
                print(f"Heard: {result}")
                
                # Check if the wake phrase is in the result
                if wake_phrase.lower() in result:
                    return True
                return False

            except sr.UnknownValueError:
                # Silently continue listening on speech not understood
                print("Did not understand audio (continuing to listen)")
                return False
            except sr.RequestError:
                print("Error: Could not connect to speech recognition service")
                return False
            except sr.WaitTimeoutError:
                # Silently continue on timeout
                print("No speech detected (continuing to listen)")
                return False
