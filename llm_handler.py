# llm_handler.py

import json
import re
from groq import Groq

class LLMHandler:
    def __init__(self, api_key):
        """Initialize the LLM handler with the API key."""
        self.client = Groq(api_key=api_key)

    def process_instruction(self, text):
        """Send a structured request to the LLM and extract payee and amount."""
        prompt = f'''
        The following text is a payment instruction. Your task is to extract the payee's name and the amount to be paid. 
        The name should be lowercase, and the amount should be a number.

        Instruction: "{text}"

        Return only the result as a JSON object with two fields: "payee" and "amount".
        '''
        
        response = self.client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": prompt
            }],
            model="llama3-8b-8192"
        )
        
        # Log the raw response for debugging
        raw_content = response.choices[0].message.content
        print(f"Raw LLM Response: {raw_content}")  # Debug print statement to see raw LLM response
        
        # Clean up the response to isolate the JSON part
        json_match = re.search(r'{.*}', raw_content, re.DOTALL)  # Match everything inside the JSON braces
        if json_match:
            json_text = json_match.group(0)
            try:
                result = json.loads(json_text)  # Parse the cleaned JSON text
                return result
            except json.JSONDecodeError:
                print("Error: Unable to parse the LLM response as JSON.")
                return None
        else:
            print("Error: No JSON object found in the LLM response.")
            return None
